"""Consistencia de municipios y calibración agregada del escenario simulado."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
checks=[]
def check(name,ok):
 checks.append({'prueba':name,'correcto':bool(ok)});print(('OK ' if ok else 'ERROR ')+name)
 if not ok:raise AssertionError(name)
seed=pd.read_csv(ROOT/'data/seed/municipios_tlaxcala.csv',dtype={'clave_municipio_inegi':str});mapping=seed.set_index('sucursal_id').nombre
check('20 municipios con ID y nombre únicos',len(seed)==20 and seed.sucursal_id.is_unique and seed.nombre.is_unique)
dim=pd.read_parquet(ROOT/'data/raw/sucursales')
check('Dimensión Parquet coincide con municipios',dim.nombre.equals(dim.sucursal_id.map(mapping)))
for table in ['ventas','productos','dias','productos_hora','inventario']:
 d=pd.read_parquet(ROOT/'data/gold'/table,columns=['sucursal_id','sucursal']).drop_duplicates()
 check('Nombres consistentes en '+table,d.sucursal.equals(d.sucursal_id.map(mapping)) and d.sucursal_id.nunique()==20)
calibration=json.loads((ROOT/'results/calibracion.json').read_text());gen=json.loads((ROOT/'results/generacion.json').read_text())
check('2.2 millones de pedidos y 730 días',gen['pedidos']==2200000 and gen['dias']==730)
check('Frecuencia diaria equivalente al escenario previo',np.isclose(calibration['nuevo_pedidos_sucursal_dia'],calibration['referencia_pedidos_sucursal_dia']))
check('Ticket dentro del 3% del escenario previo',abs(calibration['variacion_ticket_pct'])<3)
check('Controles de calibración correctos',all(calibration['controles'].values()))
(ROOT/'results/verificacion_municipios.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2));print(f'{len(checks)} comprobaciones correctas')
