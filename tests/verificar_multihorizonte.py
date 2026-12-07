"""Verifica cobertura, métricas, inferencia Spark y uso causal de predicciones."""
from pathlib import Path
import sys,json
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from forecast_core import HORIZONS,parse_tree,predict_forest,feature_matrix,recursive_forecast,build_cube,evaluate_predictions
checks=[]
def check(name,ok):
    checks.append({'prueba':name,'correcto':bool(ok)});print(('OK ' if ok else 'ERROR ')+name)
    if not ok:raise AssertionError(name)
m=json.loads((ROOT/'results/multihorizonte.json').read_text());future=pd.read_parquet(ROOT/'data/gold/pronostico_multihorizonte');bt=pd.read_parquet(ROOT/'data/gold/backtest_multihorizonte')
check('30 días para todas las series',len(future)==30*m['n_series'] and future.horizonte_dias.nunique()==30)
check('Claves futuras únicas',not future.duplicated(['fecha','sucursal_id','producto_id']).any())
check('Predicciones finitas y no negativas',np.isfinite(future[['prediction','baseline_semanal']].to_numpy()).all() and future.prediction.ge(0).all())
check('Fechas posteriores al historial',pd.to_datetime(future.fecha).min()>pd.Timestamp(m['fecha_ultimo_observado']))
check('Prueba posterior al entrenamiento',pd.to_datetime(bt.fecha_origen).min()>=pd.Timestamp(m['entrenado_hasta']) and (pd.to_datetime(bt.fecha)>pd.to_datetime(bt.fecha_origen)).all())
check('Todas las ventanas de prueba completas',bt.groupby(['fecha_origen','sucursal_id','producto_id']).size().eq(30).all())
check('Equivalencia numérica con Spark',m['paridad_spark_historica_max_error']<1e-8 and m['paridad_spark_recursiva_max_error']<1e-8)
check('Primer día reproduce pronóstico anterior',m['primer_dia_vs_original_max_error']<1e-8)
score,off=evaluate_predictions(bt);saved=pd.read_parquet(ROOT/'data/gold/metricas_multihorizonte').sort_values(['horizonte_dias','modelo']).reset_index(drop=True);score=score.sort_values(['horizonte_dias','modelo']).reset_index(drop=True)
check('Métricas reproducidas para todos los días de 1 a 30',list(sorted(saved.horizonte_dias.unique()))==list(HORIZONS) and np.allclose(score.select_dtypes('number'),saved.select_dtypes('number')))
for h in HORIZONS:check(f'Selección de {h} días completa',len(future[future.horizonte_dias.le(h)])==h*m['n_series'])
# Bosque pequeño que devuelve 2 si lag1 <= 1, y 0 en caso contrario.
# Partiendo de historial cero debe producir 2,0,2,0... por realimentación de sus predicciones.
forest={'features':['lag1'],'branches':['S01'],'products':['P01'],'weights':[1.],
        'trees':[parse_tree('DecisionTreeRegressionModel\n If (feature 0 <= 1.0)\n  Predict: 2.0\n Else (feature 0 > 1.0)\n  Predict: 0.0')]}
pred=recursive_forecast(np.zeros((28,1)),pd.Timestamp('2026-10-31'),[('S01','P01')],forest,30)
check('Recursión usa estimaciones anteriores',np.array_equal(pred.prediction.to_numpy(),np.tile([2.,0.],15)))
forest['trees']=[parse_tree('DecisionTreeRegressionModel\n If (feature 0 in {0.0,2.0})\n  Predict: 5.0\n Else (feature 0 not in {0.0,2.0})\n  Predict: 8.0')]
check('Divisiones categóricas conservadas',np.array_equal(predict_forest([[0],[1],[2]],forest),[5,8,5]))
# El llamador sólo entrega el prefijo disponible en el origen, aunque cambie el futuro observado.
history=np.arange(40,dtype=float).reshape(-1,1);changed=history.copy();changed[28:]=999999
f1=recursive_forecast(history[:28],'2026-08-31',[('S01','P01')],forest,30);f2=recursive_forecast(changed[:28],'2026-08-31',[('S01','P01')],forest,30)
check('Cambiar observados futuros no cambia pronóstico',np.array_equal(f1.prediction,f2.prediction))
check('Baseline sólo repite última semana conocida',np.array_equal(f1.baseline_semanal.to_numpy(),np.resize(history[21:28,0],30)))
(ROOT/'results/verificacion_multihorizonte.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2));print(f'{len(checks)} comprobaciones correctas')
