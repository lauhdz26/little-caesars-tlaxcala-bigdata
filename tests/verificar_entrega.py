"""Comprobaciones de volumen, conciliación y ausencia de fuga en ventanas."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
ROOT=Path(__file__).resolve().parents[1]
checks=[]
def check(name,ok):
    checks.append({'prueba':name,'correcto':bool(ok)})
    print(('OK ' if ok else 'ERROR ')+name)
    if not ok:raise AssertionError(name)
manifest=json.loads((ROOT/'results/generacion.json').read_text());etl=json.loads((ROOT/'results/etl.json').read_text());model=json.loads((ROOT/'results/modelo.json').read_text())
for name,key in [('pedidos','pedidos'),('detalle_pedidos','detalle_pedidos')]:
    n=sum(pq.ParquetFile(p).metadata.num_rows for p in (ROOT/'data/raw'/name).rglob('*.parquet'))
    check(f'Volumen {name}',n==manifest[key])
check('Controles ETL completos',all(x['correcto'] for x in etl['pruebas']))
sales=pd.read_parquet(ROOT/'data/gold/ventas');products=pd.read_parquet(ROOT/'data/gold/productos')
check('Pedidos de dashboard conciliados',int(sales.pedidos.sum())==manifest['pedidos'])
check('Venta neta cabecera y detalle conciliada',np.isclose(sales.venta_neta_mxn.sum(),products.venta_neta_mxn.sum(),rtol=0,atol=.02))
check('Unidades del dashboard conciliadas',int(products.unidades.sum())==etl['unidades'])
panel=pd.read_parquet(ROOT/'data/gold/demanda_diaria');check('Panel completo con ceros',len(panel)==manifest['dias']*manifest['sucursales']*manifest['productos'])
check('Clave única del panel',not panel.duplicated(['fecha','sucursal_id','producto_id']).any())
features=pd.read_parquet(ROOT/'data/gold/features')
for branch,product in [('S01','P01'),('S20','P40')]:
    g=panel[panel.sucursal_id.eq(branch)&panel.producto_id.eq(product)].sort_values('fecha').copy();g['fecha']=pd.to_datetime(g.fecha)
    g['lag1_esperado']=g.unidades.shift(1);g['lag7_esperado']=g.unidades.shift(7);g['media7_esperado']=g.unidades.shift(1).rolling(7).mean();g['media28_esperado']=g.unidades.shift(1).rolling(28).mean()
    f=features[features.sucursal_id.eq(branch)&features.producto_id.eq(product)].copy();f['fecha']=pd.to_datetime(f.fecha);merged=f.merge(g,on='fecha',suffixes=('','_base'))
    for col in ['lag1','lag7','media7','media28']:
        check(f'Ventana causal {branch}/{product}/{col}',np.allclose(merged[col],merged[col+'_esperado']))
pred=pd.read_parquet(ROOT/'data/gold/predicciones_prueba');check('Tamaño de prueba',len(pred)==model['prueba_random_forest']['n']==61*manifest['sucursales']*manifest['productos'])
for name,col in [('random_forest','prediction'),('baseline_semanal','baseline_semanal')]:
    err=pred.unidades-pred[col];m=model['prueba_'+name]
    check(f'Métricas reproducidas {name}',np.isclose(err.abs().mean(),m['MAE']) and np.isclose(np.sqrt((err**2).mean()),m['RMSE']))
future=pd.read_parquet(ROOT/'data/gold/pronostico_siguiente_dia');check('Pronóstico completo',len(future)==manifest['sucursales']*manifest['productos'] and future.pronostico_operativo.notna().all())
check('Futuro posterior al conjunto de prueba',pd.to_datetime(future.fecha).min()>pd.to_datetime(pred.fecha).max())
(ROOT/'results/verificacion.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2));print(f'{len(checks)} comprobaciones correctas')
