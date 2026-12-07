"""Extiende a 30 días el modelo MLlib existente; no reentrena ni regenera pedidos."""
import json,time,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from pyspark.ml import PipelineModel
from common import ROOT,session
from forecast_core import FEATURES,HORIZONS,parse_tree,predict_forest,feature_matrix,recursive_forecast,build_cube,evaluate_predictions


def main():
    start=time.perf_counter();metrics_path=ROOT/'results/modelo.json'
    required=[metrics_path,ROOT/'models/random_forest',ROOT/'data/gold/demanda_diaria']
    if not all(x.exists() for x in required):raise SystemExit('Primero completa ETL y entrenamiento del modelo original.')
    original=json.loads(metrics_path.read_text());s=session('Little Caesars - pronóstico hasta 30 días')
    model=PipelineModel.load(str(ROOT/'models/random_forest'));features=model.stages[-2].getInputCols()
    if features!=FEATURES:raise ValueError('Cambió la lista de variables: no usar un modelo incompatible.')
    forest={'features':features,'branches':list(model.stages[0].labels),'products':list(model.stages[1].labels),'trees':[parse_tree(t.toDebugString) for t in model.stages[-1].trees],'weights':list(map(float,model.stages[-1].treeWeights)),'model_uid':model.uid,'origen':'Árboles del modelo entrenado en Spark MLlib; inferencia equivalente, sin reentrenamiento.'}
    # Comprueba inferencia numérica independiente frente a Spark en 1200 entradas históricas.
    sample=pd.read_parquet(ROOT/'data/gold/features');sample=sample[sample.unidades.notna()].sample(n=1200,random_state=20261206)
    cols=[c for c in features if c not in ['sucursal_idx','producto_idx']]
    sample=sample[['sucursal_id','producto_id',*cols]]
    reference=model.transform(s.createDataFrame(sample)).select('features','prediction').collect()
    x=np.array([r.features.toArray() for r in reference]);expected=np.array([r.prediction for r in reference]);actual=predict_forest(x,forest)
    parity=float(np.max(np.abs(actual-expected)))
    if not np.allclose(actual,expected,rtol=1e-11,atol=1e-9):raise AssertionError(f'Inferencia distinta a Spark: {parity}')
    print(f'Equivalencia con Spark: 1200 entradas, error máximo {parity:.12f}',flush=True)
    panel=pd.read_parquet(ROOT/'data/gold/demanda_diaria');dates,series,cube=build_cube(panel,forest['branches'],forest['products'])
    last=dates[-1];cutoff=pd.Timestamp(original['reentrenamiento_final'].split('hasta ',1)[1].split(',',1)[0]);test_start=pd.Timestamp(original['prueba'][0])
    last_origin=last-pd.Timedelta(days=30)
    origins=list(pd.date_range(max(cutoff,test_start-pd.Timedelta(days=1)),last_origin,freq='D'))
    if not origins:raise ValueError('Se requieren 30 días posteriores al cierre del entrenamiento para evaluar.')
    backtests=[]
    for origin in origins:
        pos=dates.get_loc(origin)
        pred=recursive_forecast(cube[:pos+1],origin,series,forest,30)
        # Los observados futuros sólo se adjuntan después de completar la predicción recursiva.
        truth=cube[pos+1:pos+31].reshape(-1)
        pred['unidades']=truth;backtests.append(pred);print(f'Prueba con origen {origin.date()}: 30 días sin actualizar con observados futuros',flush=True)
    backtest=pd.concat(backtests,ignore_index=True);scores,offsets=evaluate_predictions(backtest)
    future=recursive_forecast(cube,last,series,forest,30)
    first=future[future.horizonte_dias==1].merge(pd.read_parquet(ROOT/'data/gold/pronostico_siguiente_dia')[['sucursal_id','producto_id','prediction']],on=['sucursal_id','producto_id'],suffixes=('','_original'))
    first_error=float(np.max(np.abs(first.prediction-first.prediction_original)))
    if not np.allclose(first.prediction,first.prediction_original,atol=1e-8,rtol=1e-10):raise AssertionError('El primer día no coincide con el pronóstico original')
    # Registra también equivalencia con Spark en variables del segundo día recursivo.
    next_history=np.vstack([cube[-27:],future[future.horizonte_dias==1].prediction.to_numpy()])
    next_x=feature_matrix(next_history,last+pd.Timedelta(days=2),series,forest)
    from pyspark.ml.linalg import Vectors
    check=s.createDataFrame([(int(i),Vectors.dense(row)) for i,row in enumerate(next_x[:200])],['idx','features'])
    next_spark=model.stages[-1].transform(check).orderBy('idx').select('prediction').toPandas().prediction.to_numpy()
    second_error=float(np.max(np.abs(next_spark-predict_forest(next_x[:200],forest))))
    if not np.allclose(next_spark,predict_forest(next_x[:200],forest),atol=1e-8,rtol=1e-10):raise AssertionError('Inferencia recursiva no equivalente')
    # Escritura después de todas las validaciones; no toca las salidas anteriores de un día.
    for name,df in [('pronostico_multihorizonte',future),('backtest_multihorizonte',backtest),('metricas_multihorizonte',scores),('metricas_por_anticipacion',offsets)]:
        dest=ROOT/f'data/gold/{name}';dest.mkdir(parents=True,exist_ok=True)
        for stale in dest.glob('*.parquet'):stale.unlink()
        df.to_parquet(dest/'parte.parquet',index=False,compression='snappy',coerce_timestamps='us')
    info={'version':2,'metodo':'Random Forest MLlib existente, pronóstico recursivo; inferencia exportada equivalente a Spark','horizontes':list(HORIZONS),'fecha_ultimo_observado':str(last.date()),'fecha_inicio':str(future.fecha.min().date()),'fecha_fin':str(future.fecha.max().date()),'modelo_operativo':original['modelo_operativo_elegido_en_validacion'],'entrenado_hasta':str(cutoff.date()),'origenes_prueba':[str(x.date()) for x in origins],'n_origenes':len(origins),'n_series':len(series),'filas_pronostico':len(future),'filas_backtest':len(backtest),'paridad_spark_historica_max_error':parity,'paridad_spark_recursiva_max_error':second_error,'primer_dia_vs_original_max_error':first_error,'huella_modelo':hashlib.sha256(json.dumps(forest,sort_keys=True).encode()).hexdigest(),'politica_promociones':'Calendario programado del simulador: (día del año + número de sucursal) módulo 11 = 0. Se considera conocido en el origen.','evaluacion':'Orígenes diarios disponibles con 30 días completos posteriores al entrenamiento. Cada origen usa sólo el historial hasta su fecha; los días siguientes se incorporan como predicciones.','seleccion':'No se ajustaron hiperparámetros ni se eligió el modelo con esta prueba multihorizonte; se conserva la selección de la validación original de un día.','limitaciones':['Datos simulados, sin validación en ventas reales.','Ventanas de prueba solapadas; sus errores no son observaciones independientes.','No son intervalos de confianza; la precisión puede disminuir a mayor plazo.','30 días es un periodo de 30 días consecutivos, no necesariamente un mes calendario.'],'metricas':scores.to_dict('records'),'segundos_preparacion':round(time.perf_counter()-start,2)}
    (ROOT/'results/multihorizonte.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
    print(scores.to_string(index=False),flush=True);print(f'Pronóstico listo: {info["fecha_inicio"]} a {info["fecha_fin"]}; {len(future):,} filas',flush=True);s.stop()
    from crear_anexo_multihorizonte import build
    build()
if __name__=='__main__':main()
