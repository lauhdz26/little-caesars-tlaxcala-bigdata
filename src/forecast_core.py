"""Inferencia del bosque Spark exportado y pronóstico recursivo sin datos futuros."""
import re
import numpy as np
import pandas as pd

HORIZONS=tuple(range(1,31))
FEATURES=['sucursal_idx','producto_idx','dow_sin','dow_cos','year_sin','year_cos','t','promocion','lag1','lag7','media7','media28']

def parse_tree(debug):
    """Convierte la representación completa de un árbol de Spark, sin aproximarlo."""
    lines=[x.strip() for x in debug.splitlines() if x.strip().startswith(('If (','Else (','Predict:'))]
    def branch(i):
        text=lines[i]
        if text.startswith('Predict:'):return {'value':float(text.split(':',1)[1])},i+1
        match=re.fullmatch(r'If \(feature (\d+) (<=|in) (.*)\)',text)
        if not match:raise ValueError('División de árbol no reconocida: '+text)
        feature,op,cut=match.groups();left,j=branch(i+1)
        if j>=len(lines) or not lines[j].startswith('Else ('):raise ValueError('Árbol incompleto')
        right,j=branch(j+1)
        node={'feature':int(feature),'left':left,'right':right}
        if op=='<=':node['threshold']=float(cut)
        else:node['categories']=[float(x.strip()) for x in cut.strip('{}').split(',') if x.strip()]
        return node,j
    tree,end=branch(0)
    if end!=len(lines):raise ValueError('Quedaron ramas sin interpretar')
    return tree

def predict_forest(x,forest):
    x=np.asarray(x,dtype='float64')
    if x.ndim!=2 or not np.isfinite(x).all():raise ValueError('Variables no válidas')
    def visit(node,ids,out):
        if len(ids)==0:return
        if 'value' in node:out[ids]=node['value'];return
        values=x[ids,node['feature']]
        condition=values<=node['threshold'] if 'threshold' in node else np.isin(values,node['categories'])
        visit(node['left'],ids[condition],out);visit(node['right'],ids[~condition],out)
    total=np.zeros(len(x));weights=np.asarray(forest['weights'],dtype=float)
    for tree,weight in zip(forest['trees'],weights):
        out=np.empty(len(x));visit(tree,np.arange(len(x)),out);total+=weight*out
    return total/weights.sum()

def feature_matrix(history,date,series,forest):
    if len(history)<28:raise ValueError('Se necesitan al menos 28 días previos')
    date=pd.Timestamp(date);dow=(date.dayofweek+1)%7
    values={
        'sucursal_idx':np.array([forest['branches'].index(b) for b,p in series]),
        'producto_idx':np.array([forest['products'].index(p) for b,p in series]),
        'dow_sin':np.sin(2*np.pi*dow/7), 'dow_cos':np.cos(2*np.pi*dow/7),
        'year_sin':np.sin(2*np.pi*date.dayofyear/365.25),'year_cos':np.cos(2*np.pi*date.dayofyear/365.25),
        't':float((date-pd.Timestamp('2024-11-01')).days),
        'promocion':np.array([(date.dayofyear+int(b[1:]))%11==0 for b,p in series],dtype=float),
        'lag1':history[-1], 'lag7':history[-7], 'media7':history[-7:].mean(axis=0),'media28':history[-28:].mean(axis=0)
    }
    return np.column_stack([np.broadcast_to(values[name],(len(series),)) for name in forest['features']])

def recursive_forecast(observed,origin,series,forest,days=30):
    """observed sólo contiene datos hasta origin. Baseline repite la última semana."""
    if not 1<=days<=30:raise ValueError('Horizonte admitido: de 1 a 30 días')
    history=np.array(observed[-28:],dtype='float64',copy=True)
    if len(history)<28 or not np.isfinite(history).all():raise ValueError('Historial incompleto')
    lastweek=history[-7:].copy();result=[]
    for step in range(1,days+1):
        date=pd.Timestamp(origin)+pd.Timedelta(days=step)
        prediction=np.maximum(0,predict_forest(feature_matrix(history,date,series,forest),forest))
        baseline=lastweek[(step-1)%7]
        result.append(pd.DataFrame({'fecha_origen':pd.Timestamp(origin),'fecha':date,'horizonte_dias':step,'sucursal_id':[b for b,p in series],'producto_id':[p for b,p in series],'prediction':prediction,'baseline_semanal':baseline}))
        history=np.vstack([history[1:],prediction])
    return pd.concat(result,ignore_index=True)

def build_cube(panel,branches,products):
    p=panel.copy();p['fecha']=pd.to_datetime(p.fecha).dt.normalize()
    if p.duplicated(['fecha','sucursal_id','producto_id']).any():raise ValueError('Claves diarias duplicadas')
    dates=pd.date_range(p.fecha.min(),p.fecha.max());series=[(b,pr) for b in sorted(branches) for pr in sorted(products)]
    idx=pd.MultiIndex.from_product([dates,sorted(branches),sorted(products)],names=['fecha','sucursal_id','producto_id'])
    values=p.set_index(['fecha','sucursal_id','producto_id']).unidades.reindex(idx)
    if values.isna().any():raise ValueError('Faltan fechas o series en el panel diario')
    return dates,series,values.to_numpy(dtype=float).reshape(len(dates),len(series))

def evaluate_predictions(backtest):
    records=[];by_offset=[]
    def errors(frame,prediction):
        e=frame[prediction].to_numpy()-frame.unidades.to_numpy()
        return {'MAE':float(np.mean(np.abs(e))),'RMSE':float(np.sqrt(np.mean(e**2)))}
    for h in HORIZONS:
        sub=backtest[backtest.horizonte_dias<=h]
        sums=sub.groupby(['fecha_origen','sucursal_id','producto_id'],as_index=False)[['unidades','prediction','baseline_semanal']].sum()
        for name,col in [('Random Forest recursivo','prediction'),('Baseline semanal recursivo','baseline_semanal')]:
            records.append({'horizonte_dias':h,'modelo':name,'observaciones_diarias':len(sub),'ventanas_serie':len(sums),'MAE_diario':errors(sub,col)['MAE'],'RMSE_diario':errors(sub,col)['RMSE'],'MAE_total_periodo':errors(sums,col)['MAE'],'RMSE_total_periodo':errors(sums,col)['RMSE']})
    for step,sub in backtest.groupby('horizonte_dias'):
        for name,col in [('Random Forest recursivo','prediction'),('Baseline semanal recursivo','baseline_semanal')]:by_offset.append({'dia_anticipacion':int(step),'modelo':name,**errors(sub,col)})
    return pd.DataFrame(records),pd.DataFrame(by_offset)
