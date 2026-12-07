"""Demanda diaria por sucursal y SKU. Evaluación cronológica a un día."""
import json,time,datetime
from pyspark.sql import functions as F,Window
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer,VectorAssembler
from pyspark.ml.regression import RandomForestRegressor
from common import ROOT,session,load,write

FEATURES=['sucursal_idx','producto_idx','dow_sin','dow_cos','year_sin','year_cos','t','promocion','lag1','lag7','media7','media28']
def metrics(df,col='prediction'):
    r=df.agg(F.avg(F.abs(F.col('unidades')-F.col(col))).alias('MAE'),F.sqrt(F.avg(F.pow(F.col('unidades')-F.col(col),2))).alias('RMSE'),F.count('*').alias('n')).first().asDict();return r

def main():
    start=time.perf_counter();s=session('Little Caesars - Spark MLlib')
    base=load(s,'demanda_diaria','gold');last=base.agg(F.max('fecha')).first()[0];nextday=last+datetime.timedelta(days=1)
    future=base.select('sucursal_id','producto_id').distinct().withColumn('fecha',F.lit(nextday)).withColumn('unidades',F.lit(None).cast('double'))
    future=future.withColumn('promocion',((F.dayofyear('fecha')+F.substring('sucursal_id',2,3).cast('int'))%11==0).cast('int'))
    panel=base.unionByName(future).withColumn('t',F.datediff('fecha',F.lit('2024-11-01')).cast('double'))
    win=Window.partitionBy('sucursal_id','producto_id').orderBy('t')
    panel=panel.withColumn('lag1',F.lag('unidades',1).over(win)).withColumn('lag7',F.lag('unidades',7).over(win)).withColumn('media7',F.avg('unidades').over(win.rowsBetween(-7,-1))).withColumn('media28',F.avg('unidades').over(win.rowsBetween(-28,-1)))
    for name,angle in [('dow',2*3.141592653589793*(F.dayofweek('fecha')-1)/7),('year',2*3.141592653589793*F.dayofyear('fecha')/365.25)]:
        panel=panel.withColumn(name+'_sin',F.sin(angle)).withColumn(name+'_cos',F.cos(angle))
    panel=panel.filter(F.col('t')>=28).dropna(subset=['lag1','lag7','media7','media28'])
    write(panel,'features','gold');panel=load(s,'features','gold').cache()
    train=panel.filter(F.col('fecha')<'2026-07-01');val=panel.filter((F.col('fecha')>='2026-07-01')&(F.col('fecha')<'2026-09-01'));test=panel.filter((F.col('fecha')>='2026-09-01')&(F.col('fecha')<=F.lit(last)))
    candidates=[];best=None;best_rmse=float('inf')
    for depth in [8,12]:
        pipeline=Pipeline(stages=[StringIndexer(inputCol='sucursal_id',outputCol='sucursal_idx',handleInvalid='keep'),StringIndexer(inputCol='producto_id',outputCol='producto_idx',handleInvalid='keep'),VectorAssembler(inputCols=FEATURES,outputCol='features'),RandomForestRegressor(featuresCol='features',labelCol='unidades',seed=20261206,numTrees=32,maxDepth=depth,maxBins=64,minInstancesPerNode=10,subsamplingRate=.8)])
        fitted=pipeline.fit(train);m=metrics(fitted.transform(val));candidates.append({'maxDepth':depth,'numTrees':32,**m});print('Validación',candidates[-1],flush=True)
        if m['RMSE']<best_rmse:best_rmse=m['RMSE'];best=pipeline;best_depth=depth
    val_baseline=metrics(val,'lag7');operational='Random Forest' if best_rmse<val_baseline['RMSE'] else 'Baseline semanal'
    model=best.fit(panel.filter(F.col('fecha')<'2026-09-01'));model.write().overwrite().save(str(ROOT/'models/random_forest'))
    pred=model.transform(test).withColumn('prediction',F.greatest(F.lit(0.),F.col('prediction')))
    test_rf=metrics(pred);test_base=metrics(test,'lag7');out=pred.select('fecha','sucursal_id','producto_id','unidades','prediction',F.col('lag7').alias('baseline_semanal'))
    write(out,'predicciones_prueba','gold')
    forecast=model.transform(panel.filter(F.col('fecha')==F.lit(nextday))).select('fecha','sucursal_id','producto_id',F.greatest(F.lit(0.),F.col('prediction')).alias('prediction'),F.col('lag7').alias('baseline_semanal'))
    forecast=forecast.withColumn('pronostico_operativo',F.col('prediction') if operational=='Random Forest' else F.col('baseline_semanal'));write(forecast,'pronostico_siguiente_dia','gold')
    r={'objetivo':'unidades diarias por sucursal y producto (SKU); combos son un SKU','horizonte':'un día; prueba con actualización diaria del historial observado','entrenamiento_inicial':['2024-11-29','2026-06-30'],'validacion':['2026-07-01','2026-08-31'],'prueba':['2026-09-01',str(last)],'reentrenamiento_final':'hasta 2026-08-31, sin usar objetivos de prueba','filas_entrenamiento_inicial':train.count(),'candidatos_validacion':candidates,'baseline_validacion':val_baseline,'profundidad_elegida':best_depth,'modelo_operativo_elegido_en_validacion':operational,'prueba_random_forest':test_rf,'prueba_baseline_semanal':test_base,'mejora_RMSE_rf_vs_baseline_pct':100*(test_base['RMSE']-test_rf['RMSE'])/test_base['RMSE'],'importancia_variables':dict(zip(FEATURES,map(float,model.stages[-1].featureImportances.toArray()))),'fecha_pronostico':str(nextday),'segundos_modelo':round(time.perf_counter()-start,2),'limitacion':'Datos sintéticos; no demuestra precisión en sucursales reales. No es un pronóstico de 61 días emitido de una sola vez.'}
    (ROOT/'results/modelo.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps(r,ensure_ascii=False,indent=2),flush=True);panel.unpersist();s.stop()
if __name__=='__main__':main()
