"""Validación completa, agregados, panel de demanda e inventario coherente."""
import json,time
import numpy as np
import pandas as pd
from pyspark.sql import functions as F
from common import ROOT,session,load,write

def main():
    start=time.perf_counter();s=session('Little Caesars - ETL')
    o=load(s,'pedidos').drop('anio','mes_num').withColumn('fecha',F.to_date('fecha')).withColumn('mes',F.date_format('fecha','yyyy-MM'))
    d=load(s,'detalle_pedidos').drop('anio','mes_num');c=load(s,'catalogo');b=load(s,'sucursales').select('sucursal_id',F.col('nombre').alias('sucursal'))
    o=o.join(F.broadcast(b),'sucursal_id')
    counts=o.agg(F.count('*').alias('filas'),F.countDistinct('pedido_id').alias('ids'),F.sum(F.col('pedido_id').isNull().cast('int')).alias('nulos'),F.min('fecha').alias('desde'),F.max('fecha').alias('hasta')).first().asDict()
    checks=[]
    def check(name,value,ok):
        checks.append({'prueba':name,'resultado':str(value),'correcto':bool(ok)})
        print(name,value,ok,flush=True)
    check('IDs de pedidos',f"{counts['filas']:,} filas; {counts['ids']:,} únicos; {counts['nulos']} nulos",counts['filas']==counts['ids'] and counts['nulos']==0)
    line_total=d.groupBy('pedido_id').agg(F.sum(F.round(F.col('importe_linea_mxn')*100).cast('long')).alias('detalle_centavos'))
    recon=o.select('pedido_id','subtotal_mxn').join(line_total,'pedido_id','full')
    r=recon.agg(F.sum((F.col('subtotal_mxn').isNull()|F.col('detalle_centavos').isNull()).cast('int')).alias('huerfanos'),F.max(F.abs(F.round(F.col('subtotal_mxn')*100)-F.col('detalle_centavos'))).alias('error')).first()
    check('Pedido y detalle',f"sin contraparte: {r.huerfanos}; error máximo: {r.error} centavos",r.huerfanos==0 and r.error==0)
    bad=d.filter((F.col('cantidad')<=0)|(F.abs(F.col('cantidad')*F.col('precio_unitario_mxn')-F.col('importe_linea_mxn'))>.005)).count()
    check('Cantidad y precio por línea',bad,bad==0)
    unknown=d.join(F.broadcast(c.select('producto_id')),'producto_id','left_anti').count();check('Productos desconocidos',unknown,unknown==0)
    bad=o.filter(F.abs(F.col('subtotal_mxn')-F.col('descuento_mxn')-F.col('total_productos_mxn'))>.005).count();check('Subtotal menos descuento',bad,bad==0)
    if not all(x['correcto'] for x in checks):raise ValueError('Falló integridad de ventas')
    write(o,'pedidos',partition=['mes'])
    attrs=['pedido_id','fecha','mes','sucursal_id','sucursal','canal','dia_semana','hora','subtotal_mxn','descuento_mxn']
    e=d.join(o.select(*attrs),'pedido_id').join(F.broadcast(c),'producto_id')
    e=e.withColumn('venta_neta_mxn',F.col('importe_linea_mxn')*(1-F.col('descuento_mxn')/F.col('subtotal_mxn'))).withColumn('costo_directo_mxn',F.col('cantidad')*F.col('costo_directo_unitario_simulado_mxn'))
    e=e.withColumn('comision_app_mxn',F.when(F.col('canal')=='App de reparto',F.col('venta_neta_mxn')*.22).otherwise(0)).withColumn('contribucion_mxn',F.col('venta_neta_mxn')-F.col('costo_directo_mxn')-F.col('comision_app_mxn')).withColumn('hora_num',F.substring('hora',1,2).cast('int'))
    write(e,'lineas_ventas',partition=['mes']);e=load(s,'lineas_ventas','curated')
    keys=['mes','sucursal_id','sucursal','canal'];money=['venta_neta_mxn','costo_directo_mxn','comision_app_mxn','contribucion_mxn']
    sales=o.groupBy(*keys).agg(F.count('*').alias('pedidos'),F.sum('subtotal_mxn').alias('bruto_mxn'),F.sum('descuento_mxn').alias('descuento_mxn'),F.sum('total_productos_mxn').alias('venta_neta_mxn'))
    costs=e.groupBy(*keys).agg(*[F.sum(x).alias(x) for x in money[1:]])
    sales=sales.join(costs,keys).withColumn('ticket_promedio_mxn',F.col('venta_neta_mxn')/F.col('pedidos')).withColumn('margen_contribucion_pct',F.col('contribucion_mxn')/F.col('venta_neta_mxn'))
    write(sales,'ventas','gold')
    products=e.groupBy(*keys,'producto_id','producto','categoria').agg(F.sum('cantidad').alias('unidades'),*[F.sum(x).alias(x) for x in money]);write(products,'productos','gold')
    days=o.groupBy(*keys,'dia_semana').agg(F.count('*').alias('pedidos'),F.sum('total_productos_mxn').alias('venta_neta_mxn'));write(days,'dias','gold')
    hours=e.groupBy(*keys,'dia_semana','hora_num','producto').agg(F.sum('cantidad').alias('unidades'),F.countDistinct('pedido_id').alias('pedidos_con_producto'));write(hours,'productos_hora','gold')
    daily=e.groupBy('fecha','sucursal_id','producto_id').agg(F.sum('cantidad').cast('double').alias('unidades'))
    calendar=load(s,'calendario').select(F.to_date('fecha').alias('fecha'),'sucursal_id','promocion')
    grid=calendar.crossJoin(F.broadcast(c.select('producto_id'))).join(daily,['fecha','sucursal_id','producto_id'],'left').fillna({'unidades':0.})
    write(grid,'demanda_diaria','gold')
    # El BOM original ya incluye consumo de combos; no volver a expandir componentes.
    usage=daily.join(F.broadcast(load(s,'consumo_por_producto')),'producto_id').groupBy('fecha','sucursal_id','insumo_id').agg(F.sum(F.col('unidades')*F.col('cantidad_por_unidad')).alias('consumo_ventas')).toPandas()
    usage['fecha']=pd.to_datetime(usage.fecha)
    ins=pd.read_csv(ROOT/'data/seed/insumos.csv');br=b.toPandas();dates=pd.date_range(str(counts['desde']),str(counts['hasta']))
    idx=pd.MultiIndex.from_product([dates,br.sucursal_id,ins.insumo_id],names=['fecha','sucursal_id','insumo_id'])
    stock=usage.set_index(['fecha','sucursal_id','insumo_id']).reindex(idx,fill_value=0).reset_index().merge(ins[['insumo_id','unidad']],on='insumo_id')
    stock=stock.sort_values(['sucursal_id','insumo_id','fecha']).reset_index(drop=True)
    rng=np.random.default_rng(20261206);records=[];expected=stock.groupby(['sucursal_id','insumo_id']).consumo_ventas.mean()
    for (branch,ingredient),g in stock.groupby(['sucursal_id','insumo_id'],sort=True):
        avg=float(expected.loc[(branch,ingredient)]);minimum=round(avg*1.2,3);balance=round(avg*2,3)
        for row in g.itertuples(index=False):
            use=round(float(row.consumo_ventas),3);waste=round(use*rng.uniform(.001,.015),3);initial=balance
            planned=round(avg*2.5,3) if initial<minimum else 0.
            extra=round(max(0,use+waste-initial-planned),3);balance=round(initial+planned+extra-use-waste,3)
            records.append((row.fecha,branch,ingredient,row.unidad,initial,planned,extra,use,waste,balance,minimum,int(balance<minimum)))
    inv=pd.DataFrame(records,columns=['fecha','sucursal_id','insumo_id','unidad','existencia_inicial','recibido_programado','recibido_extraordinario','consumo_ventas','merma','existencia_final','nivel_minimo','bajo_minimo'])
    err=(inv.existencia_inicial+inv.recibido_programado+inv.recibido_extraordinario-inv.consumo_ventas-inv.merma-inv.existencia_final).abs().max()
    prev=inv.groupby(['sucursal_id','insumo_id']).existencia_final.shift(1);continuity=(inv.existencia_inicial-prev).abs().max()
    check('Balance inventario',f'error máximo {err:.8f}',err<.0001);check('Continuidad inventario',f'error máximo {continuity:.8f}',continuity<.0001)
    inv.to_parquet(ROOT/'data/curated/inventario_diario.parquet',index=False,compression='snappy',coerce_timestamps='us')
    inv['mes']=inv.fecha.dt.strftime('%Y-%m');inv=inv.merge(br,on='sucursal_id').sort_values('fecha')
    summary=inv.groupby(['mes','sucursal_id','sucursal','insumo_id','unidad'],as_index=False).agg(observaciones=('bajo_minimo','size'),dias_bajo_minimo=('bajo_minimo','sum'),dias_sin_existencia=('existencia_final',lambda x:(x<=0).sum()),consumo=('consumo_ventas','sum'),merma=('merma','sum'),existencia_final_promedio=('existencia_final','mean'),existencia_final_cierre=('existencia_final','last'),nivel_minimo_cierre=('nivel_minimo','last'),fecha_corte=('fecha','last'))
    (ROOT/'data/gold/inventario').mkdir(parents=True,exist_ok=True);summary.to_parquet(ROOT/'data/gold/inventario/parte.parquet',index=False,coerce_timestamps='us')
    pd.DataFrame(checks).to_parquet(ROOT/'data/gold/calidad.parquet',index=False)
    if not all(x['correcto'] for x in checks):raise ValueError('Falló inventario')
    totals=load(s,'lineas_ventas','curated').agg(F.count('*').alias('lineas'),F.sum('cantidad').alias('unidades'),F.sum('venta_neta_mxn').alias('venta_neta_mxn')).first().asDict()
    manifest={'spark_version':s.version,'master':s.sparkContext.master,'pedidos':counts['filas'],'desde':str(counts['desde']),'hasta':str(counts['hasta']),**totals,'inventario_filas':len(inv),'pruebas':checks,'segundos_etl':round(time.perf_counter()-start,2)}
    manifest['bytes_parquet_por_capa']={layer:sum(p.stat().st_size for p in (ROOT/f'data/{layer}').rglob('*.parquet')) for layer in ['raw','curated','gold']}
    (ROOT/'results/etl.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print(json.dumps(manifest,ensure_ascii=False,indent=2),flush=True);s.stop()
if __name__=='__main__':main()
