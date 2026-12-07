"""Anexo reproducible del pronóstico a varios días, con métricas de la ejecución."""
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
ROOT=Path(__file__).resolve().parents[1]
def build():
    info=json.loads((ROOT/'results/multihorizonte.json').read_text());score=pd.read_parquet(ROOT/'data/gold/metricas_multihorizonte');future=pd.read_parquet(ROOT/'data/gold/pronostico_multihorizonte');offset=pd.read_parquet(ROOT/'data/gold/metricas_por_anticipacion')
    dest=ROOT/'docs';dest.mkdir(exist_ok=True)
    styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='BodyES',fontName='Times-Roman',fontSize=11,leading=13.5,spaceAfter=8))
    styles['Title'].fontName='Times-Bold';styles['Title'].fontSize=19;styles['Title'].leading=23
    styles['Heading1'].fontName='Times-Bold';styles['Heading1'].fontSize=15
    story=[]
    def p(text):story.append(Paragraph(text,styles['BodyES']))
    story.append(Paragraph('Pronóstico de demanda de 1 a 30 días',styles['Title']))
    p('Anexo técnico - Little Caesars, caso académico con datos simulados<br/>Ángel Mauricio Sánchez Maldonado, UPIIT-IPN')
    p('La extensión reutiliza el Random Forest entrenado con Spark MLlib. Se exportan sus árboles sin reentrenamiento y se verifica que la inferencia numérica coincida con Spark. Esta representación permite calcular varios pasos sin iniciar una tarea Spark por cada día, sucursal y producto.')
    p('Para cada fecha se calculan el calendario, promoción programada, rezagos y medias históricas. Después de estimar un día, su predicción se agrega al historial que utilizarán los siguientes. Nunca se incorporan ventas observadas posteriores al origen de emisión. El baseline repite la última semana conocida, incluso después del séptimo día.')
    p(f"El modelo fue entrenado hasta {info['entrenado_hasta']}. Se evaluaron {info['n_origenes']} fechas de origen entre {info['origenes_prueba'][0]} y {info['origenes_prueba'][-1]}, con {info['n_series']} series y 30 días completos por origen. Las ventanas se solapan; no son observaciones independientes. No se modificó la selección de modelo ni se ajustaron parámetros con esta prueba.")
    rows=[['Días','Modelo','MAE diario','RMSE diario','MAE total','RMSE total']]
    for r in score[score.horizonte_dias.isin([1,2,3,4,7,14,30])].itertuples(index=False):rows.append([str(r.horizonte_dias),'RF' if r.modelo.startswith('Random') else 'Semanal',f'{r.MAE_diario:.3f}',f'{r.RMSE_diario:.3f}',f'{r.MAE_total_periodo:.3f}',f'{r.RMSE_total_periodo:.3f}'])
    t=Table(rows,colWidths=[37,67,82,82,82,82],repeatRows=1);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#FFF0E3')),('GRID',(0,0),(-1,-1),.35,colors.lightgrey),('FONTNAME',(0,0),(-1,-1),'Times-Roman'),('FONTSIZE',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.append(t);story.append(Spacer(1,10))
    p('MAE y RMSE diarios se calculan sobre los días incluidos en cada ventana. Los errores del total comparan la suma de ventas pronosticadas y observadas del periodo por sucursal-SKU-origen. Un modelo puede mejorar el error diario y empeorar el del total; ambas medidas se presentan sin escoger sólo la más favorable.')
    p('Estas métricas no sustituyen la prueba original de un día con actualización diaria de observados: el protocolo y las fechas evaluadas son diferentes. Tampoco constituyen intervalos de confianza ni prueban desempeño sobre sucursales reales.')
    story.append(PageBreak());story.append(Paragraph('Uso en el dashboard y resultados',styles['Heading1']))
    p(f"El campo numérico permite cualquier cantidad entera de 1 a 30 días. Las predicciones del escenario abarcan {info['fecha_inicio']} a {info['fecha_fin']}, después del último día observado ({info['fecha_ultimo_observado']}). Se muestran total del periodo, promedio diario, día de mayor demanda, gráfica, tabla y descarga CSV para el producto y sucursal seleccionados.")
    example=future[future.sucursal_id.eq('S01')&future.producto_id.eq('P01')].sort_values('fecha')
    fig,ax=plt.subplots(figsize=(8,2.8));ax.plot(pd.to_datetime(example.fecha),example.prediction,label='Random Forest recursivo',color='#F47721');ax.plot(pd.to_datetime(example.fecha),example.baseline_semanal,label='Última semana repetida',color='#777777',ls='--');ax.set_ylabel('Unidades estimadas');ax.set_title('Ejemplo: S01 / P01, 30 días');ax.legend(fontsize=8);fig.autofmt_xdate();fig.tight_layout();file=dest/'pronostico_30_dias.png';fig.savefig(file,dpi=150);plt.close(fig);story.append(Image(str(file),width=465,height=163));story.append(Spacer(1,9))
    fig,ax=plt.subplots(figsize=(8,2.8))
    for name,g in offset.groupby('modelo'):ax.plot(g.dia_anticipacion,g.RMSE,label=name)
    ax.set_xlabel('Días de anticipación');ax.set_ylabel('RMSE del día exacto (unidades)');ax.legend(fontsize=8);fig.tight_layout();file=dest/'error_por_anticipacion.png';fig.savefig(file,dpi=150);plt.close(fig);story.append(Image(str(file),width=465,height=163));story.append(Spacer(1,9))
    p('Las métricas históricas son globales para todas las series, aunque el gráfico de pronóstico cambia con la sucursal y producto. El modelo operativo sigue siendo el elegido con la validación original. La comparación multihorizonte no se utiliza para escoger retrospectivamente el mejor modelo en cada periodo.')
    p('La promoción futura procede del calendario programado del simulador y se supone conocida al emitir el pronóstico. Las cantidades decimales representan demanda esperada. Treinta días son días consecutivos, no necesariamente un mes calendario. La incertidumbre y validación externa permanecen como trabajo futuro.')
    def footer(canvas,doc):canvas.setFont('Times-Roman',9);canvas.drawString(54,28,'Caso académico con datos simulados - Anexo multihorizonte');canvas.drawRightString(558,28,str(doc.page))
    path=dest/'Anexo_Pronostico_30_Dias.pdf';SimpleDocTemplate(str(path),pagesize=(612,792),leftMargin=66,rightMargin=66,topMargin=44,bottomMargin=44,title='Pronóstico de demanda hasta 30 días',author='Ángel Mauricio Sánchez Maldonado').build(story,onFirstPage=footer,onLaterPages=footer)
    print('Anexo creado: docs/Anexo_Pronostico_30_Dias.pdf')
if __name__=='__main__':build()
