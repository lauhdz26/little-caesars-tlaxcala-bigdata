"""Generación vectorizada por mes; memoria acotada y semilla reproducible."""
from pathlib import Path
import argparse, json, time
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parents[1]
DAYS=['lunes','martes','miércoles','jueves','viernes','sábado','domingo']

def generate(orders=2_200_000,seed=20261206,root=ROOT):
    start=time.perf_counter(); rng=np.random.default_rng(seed)
    out=root/'data/raw'; out.mkdir(parents=True,exist_ok=True)
    # Nunca mezclar dos ejecuciones en una misma carpeta.
    if (out/'pedidos').exists():
        raise SystemExit('Ya existe data/raw/pedidos. Usa otra copia del proyecto o mueve data/raw antes de regenerar.')
    cat=pd.read_csv(root/'data/seed/catalogo.csv'); profile=json.loads((root/'data/seed/perfil_base.json').read_text())
    municipal=pd.read_csv(root/'data/seed/municipios_tlaxcala.csv',dtype={'clave_municipio_inegi':str})
    branches=municipal[['sucursal_id','nombre','clave_municipio_inegi','factor_demanda_simulado']].copy()
    branches['apertura']='11:00';branches['cierre']='22:00'
    branches['origen_dato']='simulado'
    dates=pd.date_range('2024-11-01','2026-10-31'); calendar=pd.MultiIndex.from_product([dates,branches.sucursal_id],names=['fecha','sucursal_id']).to_frame(index=False)
    calendar['promocion']=((calendar.fecha.dt.dayofyear+calendar.sucursal_id.str[1:].astype(int))%11==0).astype('int32')
    branch_scale=branches.factor_demanda_simulado.to_numpy(dtype=float); day=calendar.fecha.dt.dayofweek
    # Factores explícitos, sin copiar pedidos: fin de semana, ciclo anual, crecimiento y promoción.
    weights=np.where(day>=5,3.,1.)*(1+.12*np.cos(2*np.pi*(calendar.fecha.dt.dayofyear-355)/365.25))
    weights=weights*(1+.1*(calendar.fecha-dates[0]).dt.days/len(dates))*(1+.18*calendar.promocion)
    weights=weights*np.tile(branch_scale,len(dates))*rng.lognormal(0,.08,len(calendar))
    calendar['peso']=weights; calendar['mes']=calendar.fecha.dt.strftime('%Y-%m')
    months=calendar.mes.unique(); monthly_weights=calendar.groupby('mes',sort=True).peso.sum().reindex(months).to_numpy()
    counts=rng.multinomial(orders,monthly_weights/monthly_weights.sum())
    for name,df in [('catalogo',cat),('sucursales',branches),('calendario',calendar.drop(columns='peso')),('insumos',pd.read_csv(root/'data/seed/insumos.csv')),('consumo_por_producto',pd.read_csv(root/'data/seed/consumo_por_producto.csv')),('componentes_combo',pd.read_csv(root/'data/seed/componentes_combo.csv'))]:
        folder=out/name;folder.mkdir();pq.write_table(pa.Table.from_pandas(df,preserve_index=False),folder/'parte.parquet',compression='snappy',coerce_timestamps='us',allow_truncated_timestamps=True)
    p=cat.producto_id.map(profile['product_weights']).fillna(.001).to_numpy();p=p/p.sum()
    # Calibra cantidades para aproximar el ticket del escenario anterior, manteniendo precios del catálogo.
    app_share=profile['app_share']
    expected_price=float(np.sum(p*((1-app_share)*cat.precio_base_mostrador_mxn.to_numpy()+app_share*cat.precio_base_app_mxn.to_numpy())))
    target_ticket=profile['reference_mean_ticket_mxn']
    expected_quantity=target_ticket/(1.5*expected_price*(1-.10/11))
    qty_probs=np.array([1-(expected_quantity-1-.02)-.01,expected_quantity-1-.02,.01])
    if (qty_probs<0).any() or not np.isclose(qty_probs.sum(),1):raise ValueError('Calibración de cantidades no válida')
    seq=0; line_count=0
    for month,n in zip(months,counts):
        n=int(n);slots=calendar[calendar.mes.eq(month)].reset_index(drop=True)
        selected=rng.choice(len(slots),n,p=slots.peso.to_numpy()/slots.peso.sum()); picked=slots.iloc[selected].reset_index(drop=True)
        ids=np.arange(seq+1,seq+n+1,dtype='int64'); num_lines=rng.choice([1,2,3],n,p=[.58,.34,.08]); positions=np.repeat(np.arange(n),num_lines)
        product=rng.choice(len(cat),len(positions),p=p);qty=rng.choice([1,2,3],len(positions),p=qty_probs)
        app=rng.random(n)<profile['app_share'];prices=np.where(app[positions],cat.precio_base_app_mxn.to_numpy()[product],cat.precio_base_mostrador_mxn.to_numpy()[product])
        # Precios de referencia constantes del catálogo: sin inflación comercial supuesta.
        prices=np.round(prices,2); cents=np.rint(prices*100).astype('int64')*qty
        subtotal=np.bincount(positions,weights=cents,minlength=n).astype('int64');discount=np.rint(subtotal*np.where(picked.promocion.to_numpy()==1,.10,0)).astype('int64')
        hours=rng.choice(np.arange(11,22),n,p=np.array([3,6,10,10,7,6,7,12,16,15,8])/100)
        detail=pd.DataFrame({'pedido_id':ids[positions],'producto_id':cat.producto_id.to_numpy()[product],'cantidad':qty.astype('int32'),'precio_unitario_mxn':prices,'importe_linea_mxn':cents/100,'origen_dato':'simulado'})
        order=pd.DataFrame({'pedido_id':ids,'fecha':picked.fecha.dt.date,'dia_semana':picked.fecha.dt.dayofweek.map(dict(enumerate(DAYS))),'hora':[f'{h:02d}:{m:02d}' for h,m in zip(hours,rng.integers(0,60,n))],'sucursal_id':picked.sucursal_id,'canal':np.where(app,'App de reparto','Mostrador'),'forma_pago':np.where(app,'Pago en app',np.where(rng.random(n)<.55,'Efectivo','Tarjeta')),'unidades':np.bincount(positions,weights=qty,minlength=n).astype('int32'),'subtotal_mxn':subtotal/100,'descuento_mxn':discount/100,'total_productos_mxn':(subtotal-discount)/100,'promocion':picked.promocion,'origen_dato':'simulado'})
        for name,df in [('pedidos',order),('detalle_pedidos',detail)]:
            folder=out/name/f'anio={month[:4]}'/f'mes_num={int(month[5:])}';folder.mkdir(parents=True,exist_ok=True)
            pq.write_table(pa.Table.from_pandas(df,preserve_index=False),folder/'parte.parquet',compression='snappy',coerce_timestamps='us',allow_truncated_timestamps=True)
        seq+=n;line_count+=len(detail);print(f'{month}: {seq:,} pedidos acumulados',flush=True)
    manifest={'pedidos':seq,'detalle_pedidos':line_count,'productos':len(cat),'sucursales':len(branches),'fecha_min':str(dates.min().date()),'fecha_max':str(dates.max().date()),'dias':len(dates),'semilla':seed,'origen':'simulado','segundos_generacion':round(time.perf_counter()-start,2),'bytes_raw_parquet':sum(p.stat().st_size for p in out.rglob('*.parquet')),'supuestos':{'comision_app':.22,'descuento_promocion':.10,'fin_de_semana_factor':3.,'variacion_demanda_diaria_lognormal_sigma':.08,'precios':'constantes del catálogo de referencia','ticket_objetivo_mxn':target_ticket,'probabilidades_cantidad':qty_probs.tolist(),'pedidos_diarios_por_sucursal_esperados':orders/(len(branches)*len(dates))}}
    (root/'results').mkdir(exist_ok=True);(root/'results/generacion.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print(json.dumps(manifest,ensure_ascii=False,indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--pedidos',type=int,default=2_200_000);ap.add_argument('--semilla',type=int,default=20261206);a=ap.parse_args()
    if a.pedidos<100_000:ap.error('Usa al menos 100000 pedidos para cubrir el panel de 730 días.')
    generate(a.pedidos,a.semilla)
