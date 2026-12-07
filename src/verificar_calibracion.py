"""Compara el escenario nuevo contra referencias agregadas del caso previo."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
ROOT=Path(__file__).resolve().parents[1]
def main():
    gen=json.loads((ROOT/'results/generacion.json').read_text());ref=json.loads((ROOT/'data/seed/perfil_base.json').read_text());sales=pd.read_parquet(ROOT/'data/gold/ventas')
    batches=[]
    scanner=ds.dataset(ROOT/'data/raw/pedidos',format='parquet',partitioning='hive').scanner(columns=['fecha','sucursal_id','total_productos_mxn'],batch_size=65536)
    for batch in scanner.to_batches():
        frame=batch.to_pandas();batches.append(frame.groupby(['fecha','sucursal_id'],as_index=False).agg(pedidos=('total_productos_mxn','size'),venta_neta_mxn=('total_productos_mxn','sum')))
    daily=pd.concat(batches).groupby(['fecha','sucursal_id'],as_index=False)[['pedidos','venta_neta_mxn']].sum()
    daily['fecha']=pd.to_datetime(daily.fecha);daily['fin_semana']=daily.fecha.dt.dayofweek.ge(5)
    branch=sales.groupby(['sucursal_id','sucursal'],as_index=False).agg(pedidos=('pedidos','sum'),venta_neta_mxn=('venta_neta_mxn','sum'))
    branch['pedidos_promedio_dia']=branch.pedidos/gen['dias'];branch['ticket_promedio_mxn']=branch.venta_neta_mxn/branch.pedidos
    actual_ticket=float(sales.venta_neta_mxn.sum()/sales.pedidos.sum());actual_mean=float(gen['pedidos']/(gen['sucursales']*gen['dias']))
    controls={'pedidos_objetivo':gen['pedidos']==2_200_000,'veinte_municipios_distintos':branch.sucursal.nunique()==20,'frecuencia_diaria_cercana_al_caso_previo':abs(actual_mean/ref['reference_orders_per_branch_day']-1)<.02,'ticket_cercano_al_caso_previo':abs(actual_ticket/ref['reference_mean_ticket_mxn']-1)<.03}
    if not all(controls.values()):raise AssertionError(controls)
    result={'origen':'Comparación con el caso académico anterior, también simulado. No es una validación comercial real.','referencia_pedidos':550000,'referencia_sucursales':10,'referencia_dias':365,'referencia_pedidos_sucursal_dia':ref['reference_orders_per_branch_day'],'referencia_ticket_promedio_mxn':ref['reference_mean_ticket_mxn'],'escenario_anterior_10M_pedidos_sucursal_dia':10000000/(20*730),'nuevo_pedidos':gen['pedidos'],'nuevo_sucursales':gen['sucursales'],'nuevo_dias':gen['dias'],'nuevo_pedidos_sucursal_dia':actual_mean,'nuevo_ticket_promedio_mxn':actual_ticket,'variacion_ticket_pct':100*(actual_ticket/ref['reference_mean_ticket_mxn']-1),'nuevo_pedidos_dia_sucursal_p50':float(daily.pedidos.median()),'nuevo_pedidos_dia_sucursal_p95':float(daily.pedidos.quantile(.95)),'nuevo_pedidos_dia_sucursal_max':int(daily.pedidos.max()),'pedidos_promedio_dia_laborable':float(daily.loc[~daily.fin_semana,'pedidos'].mean()),'pedidos_promedio_dia_fin_semana':float(daily.loc[daily.fin_semana,'pedidos'].mean()),'controles':controls,'por_municipio':branch.to_dict('records')}
    (ROOT/'results/calibracion.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));branch.to_csv(ROOT/'docs/Resumen_por_municipio.csv',index=False)
    text=['# Calibración del escenario de Tlaxcala','','Los datos siguen siendo simulados. Se ajustó el volumen para aproximar la frecuencia y ticket de la base anterior; no se validaron contra operaciones reales de Little Caesars.','','| Indicador | Base anterior | Nuevo escenario |','|---|---:|---:|',f"| Pedidos | 550,000 | {gen['pedidos']:,} |",'| Sucursales | 10 | 20 |','| Días | 365 | 730 |',f"| Pedidos diarios por sucursal | {ref['reference_orders_per_branch_day']:.2f} | {actual_mean:.2f} |",f"| Ticket medio (MXN) | {ref['reference_mean_ticket_mxn']:.2f} | {actual_ticket:.2f} |",'', 'La versión de 10 millones de pedidos implicaba 684.93 pedidos por sucursal y día. Al mantener dos años se redujo el volumen a 2.2 millones; aún contiene millones de filas transaccionales entre cabeceras y detalles. Los precios son referencias constantes del catálogo, sin una inflación comercial inventada. Las cantidades por pedido se calibran para aproximar el ticket previo.','','Los factores de demanda municipal son supuestos del escenario, no estimaciones basadas en población, sucursales reales ni estudios de mercado. La promoción y la estacionalidad también son simuladas.','','| ID interno | Municipio | Pedidos/día | Ticket (MXN) |','|---|---|---:|---:|']
    for r in branch.itertuples():text.append(f'| {r.sucursal_id} | {r.sucursal} | {r.pedidos_promedio_dia:.2f} | {r.ticket_promedio_mxn:.2f} |')
    text+=['','Los nombres se tomaron del catálogo de municipios de INEGI. Los IDs S01-S20 son claves internas, no claves oficiales.','Fuente: https://inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/nueva_estruc/889463924036.pdf','','Para reproducir: `python src/verificar_calibracion.py`.']
    (ROOT/'docs/Calibracion_datos.md').write_text('\n'.join(text));print(json.dumps({k:v for k,v in result.items() if k!='por_municipio'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
