"""Informe PDF con cifras y gráficas obtenidas exclusivamente de la ejecución."""
from pathlib import Path
import json,math,html
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.utils import ImageReader
from reportlab.graphics.shapes import Drawing,Rect,String,Line,Polygon
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs'

def main():
    OUT.mkdir(exist_ok=True)
    gen=json.loads((ROOT/'results/generacion.json').read_text());etl=json.loads((ROOT/'results/etl.json').read_text());model=json.loads((ROOT/'results/modelo.json').read_text())
    sales=pd.read_parquet(ROOT/'data/gold/ventas');products=pd.read_parquet(ROOT/'data/gold/productos');pred=pd.read_parquet(ROOT/'data/gold/predicciones_prueba')
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    monthly=sales.groupby('mes').venta_neta_mxn.sum()/1e6
    fig,ax=plt.subplots(figsize=(8,2.8));monthly.plot.bar(ax=ax,color='#F47721');ax.set_ylabel('Millones de MXN');ax.set_xlabel('Mes');ax.tick_params(axis='x',labelrotation=60);fig.tight_layout();fig.savefig(OUT/'ventas_mensuales_bigdata.png',dpi=160);plt.close(fig)
    top=products.groupby('producto').unidades.sum().nlargest(8).sort_values()
    fig,ax=plt.subplots(figsize=(8,2.6));top.plot.barh(ax=ax,color='#C8102E');ax.set_xlabel('Unidades del SKU');ax.set_ylabel('');fig.tight_layout();fig.savefig(OUT/'productos_bigdata.png',dpi=160);plt.close(fig)
    view=pred[pred.sucursal_id.eq('S01')&pred.producto_id.eq('P01')].sort_values('fecha')
    fig,ax=plt.subplots(figsize=(8,2.6))
    for col,label in [('unidades','Observado'),('prediction','Random Forest'),('baseline_semanal','Baseline semanal')]:ax.plot(pd.to_datetime(view.fecha),view[col],label=label,lw=1.2)
    ax.set_ylabel('Unidades / día');ax.legend(fontsize=8,ncol=3);fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'prediccion_ejemplo.png',dpi=160);plt.close(fig)
    styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='BodyES',fontName='Times-Roman',fontSize=11,leading=14,spaceAfter=8,alignment=TA_JUSTIFY))
    for name in ['Title','Heading1','Heading2']:styles[name].fontName='Times-Bold';styles[name].textColor=colors.HexColor('#222222')
    styles['Title'].fontSize=21;styles['Title'].leading=25;styles['Heading1'].fontSize=16;styles['Heading1'].leading=20
    story=[]
    def p(txt):story.append(Paragraph(txt,styles['BodyES']))
    def h(txt):story.append(Paragraph(txt,styles['Heading1']));story.append(Spacer(1,8))
    def table(rows,widths):
        cells=[[Paragraph(html.escape(str(v)),styles['BodyES']) for v in row] for row in rows]
        t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#FFF0E3')),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#CCCCCC')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6)]));story.append(t);story.append(Spacer(1,9))
    def img(path,width=465):
        w,hgt=ImageReader(str(path)).getSize();story.append(Image(str(path),width=width,height=width*hgt/w));story.append(Spacer(1,6))
    def page():story.append(PageBreak())
    story.append(Paragraph('Pipeline de Big Data para ventas y demanda de Little Caesars',styles['Title']))
    p('Informe técnico de implementación y evaluación')
    p('<b>Ángel Mauricio Sánchez Maldonado</b><br/>Licenciatura en Ciencia de Datos, UPIIT - Instituto Politécnico Nacional')
    p('Caso académico con datos simulados. Los nombres comerciales se utilizan únicamente para contextualizar el ejercicio. No son ventas oficiales ni resultados de operación de la empresa.')
    h('1. Problema y motivación')
    p('La planeación de una pizzería requiere conocer la demanda por sucursal, producto y horario, además del consumo de insumos. Cuando las cabeceras de pedidos, líneas de productos e inventarios se analizan por separado, resulta difícil conciliar importes y presentar indicadores consistentes.')
    p('El objetivo es implementar un flujo reproducible que ingiera datos en Parquet, valide y transforme registros con Apache Spark, almacene tablas analíticas, estime demanda diaria y permita explorar resultados mediante el dashboard de ventas e inventario desarrollado previamente.')
    h('Alcance y resultado verificable')
    p(f"Se generaron y procesaron {gen['pedidos']:,} pedidos y {gen['detalle_pedidos']:,} líneas de detalle. El escenario comprende {gen['sucursales']} sucursales, {gen['productos']} SKU y {gen['dias']} días. El volumen de entrada en Parquet, medido después del ETL, es {etl['bytes_parquet_por_capa']['raw']/1e6:.2f} MB decimales.")
    p('La solución funciona por lotes en una sola máquina con Spark local[4]. Usa herramientas que admiten procesamiento distribuido, pero esta ejecución no demuestra rendimiento en un clúster ni requiere que el volumen supere la memoria de todas las máquinas.')
    p('La entrega incluye código, generador, datos de entrada, agregados, modelo serializado, métricas e instrucciones. La publicación del repositorio y la grabación del video corresponden a pasos posteriores del equipo.')
    page();h('2. Arquitectura del sistema')
    # Diagrama vectorial autocontenido: no depende de Graphviz para regenerar el informe.
    draw=Drawing(460,330)
    boxes=[(110,275,240,42,'Semillas y generador mensual'),(110,213,240,42,'Entrada Parquet por año y mes'),(110,151,240,42,'Spark SQL: validación y ETL'),(0,79,215,44,'Parquet Gold: ventas e inventario'),(245,79,215,44,'Spark MLlib: demanda y métricas'),(110,7,240,44,'Streamlit e informe técnico')]
    for x,y,w,hh,label in boxes:
        draw.add(Rect(x,y,w,hh,fillColor=colors.HexColor('#FFF0E3'),strokeColor=colors.HexColor('#F47721'),rx=7,ry=7));draw.add(String(x+w/2,y+hh/2-3,label,textAnchor='middle',fontName='Times-Roman',fontSize=10))
    for x1,y1,x2,y2 in [(230,275,230,255),(230,213,230,193),(230,151,108,123),(215,101,245,101),(108,79,230,51),(352,79,230,51)]:
        draw.add(Line(x1,y1,x2,y2,strokeColor=colors.grey))
        theta=math.atan2(y2-y1,x2-x1)
        points=[x2,y2,x2-6*math.cos(theta)+3*math.sin(theta),y2-6*math.sin(theta)-3*math.cos(theta),x2-6*math.cos(theta)-3*math.sin(theta),y2-6*math.sin(theta)+3*math.cos(theta)]
        draw.add(Polygon(points,fillColor=colors.grey,strokeColor=colors.grey))
    story.append(draw);p('Figura 1. Flujo de datos implementado. Las tablas Gold abastecen tanto el dashboard como la evaluación del modelo; los datos se procesan fuera de las interacciones del usuario.')
    table([['Componente','Responsabilidad'],['NumPy, pandas y PyArrow','Generación mensual por lotes; escritura de Parquet con tipos compatibles.'],['Spark SQL 3.5.3','Lectura, validación completa, joins y agregaciones.'],['Parquet con Snappy','Persistencia en capas raw, curated y gold.'],['Spark MLlib','Random Forest, pipeline de variables y serialización.'],['Streamlit y Plotly','Reutilización del dashboard y nueva pestaña de predicción.']],[135,330])
    p('El inventario se construye secuencialmente sobre el consumo diario compacto calculado por Spark. La visualización lee únicamente agregados mediante pandas. No se emplean HDFS, Hive ni Pig en esta versión; Spark cubre el requisito de procesamiento Big Data y Parquet cubre la persistencia.')
    page();h('3. Dataset, volumen y generación')
    table([['Elemento','Resultado medido'],['Pedidos',f"{gen['pedidos']:,}"],['Líneas de productos',f"{gen['detalle_pedidos']:,}"],['Unidades vendidas del SKU',f"{etl['unidades']:,}"],['Sucursales / productos',f"{gen['sucursales']} / {gen['productos']}"],['Cobertura',f"{gen['fecha_min']} a {gen['fecha_max']} ({gen['dias']} días)"],['Inventario diario',f"{etl['inventario_filas']:,} registros"],['Semilla',str(gen['semilla'])]],[215,250])
    p('La base previa contenía 550,000 pedidos simulados y 826,646 líneas. Se conservaron el catálogo de 40 productos, el consumo por SKU, insumos y el perfil de frecuencia de productos y canal. Se definieron veinte sucursales simuladas identificadas por municipios de Tlaxcala, usando nombres oficiales de INEGI [4].')
    p('El generador crea pedidos nuevos: distribuye el total entre meses y combina fechas, sucursales, canales, productos, cantidades y horas. La intensidad incorpora fin de semana, estacionalidad anual, tendencia, promociones programadas y perturbación diaria lognormal. No se trata de repetir filas con nuevos identificadores.')
    p('Cada pedido contiene de una a tres líneas. Puede repetir un SKU dentro del mismo pedido; las unidades se suman y el conteo de pedidos con producto usa IDs distintos. Los importes se generan en centavos enteros y los descuentos se aplican sobre la cabecera. Los costos y la comisión del 22% son supuestos del caso académico.')
    h('Calibración frente al caso anterior')
    calibration=json.loads((ROOT/'results/calibracion.json').read_text())
    p(f"La versión de diez millones de pedidos implicaba 684.93 pedidos diarios por sucursal. Se corrigió a {calibration['nuevo_pedidos_sucursal_dia']:.2f}, igualando el promedio de {calibration['referencia_pedidos_sucursal_dia']:.2f} del caso anterior. El ticket simulado resultó en ${calibration['nuevo_ticket_promedio_mxn']:.2f} MXN, frente a ${calibration['referencia_ticket_promedio_mxn']:.2f} MXN de referencia. Los factores municipales son supuestos de simulación, no datos reales de mercado.")
    h('Almacenamiento')
    rows=[['Capa','Parquet medido (MB decimales)']]+[[layer,f"{size/1e6:.2f}"] for layer,size in etl['bytes_parquet_por_capa'].items()];table(rows,[215,250])
    p('La medición Gold de la tabla corresponde al cierre del ETL, antes de agregar variables y predicciones del modelo. Los pedidos y detalles de entrada se particionan por año y mes; los datos enriquecidos, por mes. Parquet conserva esquema, organiza por columnas y permite compresión y lectura selectiva [1, 2].')
    page();h('4. Procesamiento y calidad')
    p('Spark ingiere Parquet, normaliza fechas, añade mes y nombre de sucursal, valida claves y concilia los pedidos con las líneas. Después cruza catálogo y cabeceras, distribuye descuentos proporcionalmente y calcula venta neta, costo directo, comisión y contribución estimada.')
    p('Se producen agregados mensuales de ventas y productos, distribuciones por día de semana y hora, y un panel completo de demanda por día-sucursal-SKU. Este panel incluye ceros, para evitar entrenar sólo sobre combinaciones con ventas.')
    table([['Comprobación','Resultado'],*[[x['prueba'],x['resultado']] for x in etl['pruebas']]],[185,280])
    p('Los controles de pedidos y detalle recorren el conjunto completo, no una muestra. La validación de catálogo evita referencias desconocidas. Los descuentos y precios se concilian con tolerancia de centavos donde corresponde.')
    h('Inventario derivado del consumo')
    p('Spark multiplica las unidades diarias por el consumo de insumo por SKU. El catálogo de consumo ya incluye combos, por lo que no se vuelven a expandir sus componentes. El simulador mantiene continuidad de existencias entre días, entradas programadas bajo un umbral, abastecimiento extraordinario cuando hace falta y merma pequeña.')
    p('Se comprueba: existencia final = inicial + entradas programadas + extraordinarias - consumo - merma. También se verifica que el cierre previo sea la apertura siguiente. Este abastecimiento extraordinario evita inventarios negativos; por ello las alertas no demuestran ventas perdidas ni modelan demanda censurada.')
    page();h('5. Modelo predictivo y evaluación')
    p('El objetivo es predecir unidades del siguiente día por sucursal y SKU, sumando canales. Se utiliza RandomForestRegressor de Spark MLlib [3]. Las variables incluyen sucursal y producto categóricos, calendario cíclico, tendencia, promoción conocida, rezagos de uno y siete días y medias de siete y 28 días anteriores.')
    p('Se excluyen los primeros 28 días. Entrenamiento inicial: 29/11/2024 a 30/06/2026; validación: julio-agosto de 2026; prueba: septiembre-octubre de 2026. Se comparan profundidades 8 y 12 con 32 árboles, semilla fija y al menos diez observaciones por nodo. Se elige por RMSE de validación y se reentrena hasta el 31/08/2026.')
    table([['Modelo en prueba','MAE (unidades)','RMSE (unidades)'],['Random Forest',f"{model['prueba_random_forest']['MAE']:.4f}",f"{model['prueba_random_forest']['RMSE']:.4f}"],['Baseline semanal',f"{model['prueba_baseline_semanal']['MAE']:.4f}",f"{model['prueba_baseline_semanal']['RMSE']:.4f}"]],[205,130,130])
    p(f"Se evaluaron {model['prueba_random_forest']['n']:,} observaciones día-sucursal-SKU. La variación de RMSE de Random Forest respecto al baseline es {model['mejora_RMSE_rf_vs_baseline_pct']:.2f}% de reducción (un valor negativo indicaría aumento). La profundidad elegida es {model['profundidad_elegida']}; la política operativa elegida sólo con validación es {model['modelo_operativo_elegido_en_validacion']}.")
    img(OUT/'prediccion_ejemplo.png');p('Figura 2. Ejemplo de prueba para S01 / P01. La gráfica es una serie particular; las métricas de la tabla se calculan sobre todas las series.')
    p('MAE es el promedio del error absoluto; RMSE es la raíz del promedio del error al cuadrado. La prueba es de horizonte diario con actualización del historial observado. Para predecir un día se permiten ventas ya observadas de días previos de prueba; no se usan ventas del propio día ni posteriores. No es un pronóstico de 61 días emitido de una sola vez.')
    p(f"Se entrega además una predicción para {model['fecha_pronostico']}, día posterior al cierre del historial simulado. Su demanda real no está disponible en este escenario y no se incluye en las métricas.")
    page();h('6. Resultados y visualización')
    p(f"El escenario registra venta neta simulada de ${sales.venta_neta_mxn.sum():,.2f} MXN y ticket promedio de ${sales.venta_neta_mxn.sum()/sales.pedidos.sum():,.2f} MXN. Son resultados del generador, no estimaciones sobre una población real de clientes.")
    img(OUT/'ventas_mensuales_bigdata.png');p('Figura 3. Venta neta mensual del conjunto ampliado, agregada con Spark.')
    img(OUT/'productos_bigdata.png');p('Figura 4. Ocho SKU con más unidades. Los combos se cuentan como productos del catálogo.')
    p('Se reutilizaron el diseño, filtros y visualizaciones del dashboard previo: ventas, contexto mensual, productos, sucursales, canales, preparación por hora, inventario y calidad. La nueva versión lee tablas Gold en Parquet y añade comparación de predicciones y métricas. El campo numérico junto a municipio y producto admite cualquier cantidad entera de 1 a 30 días y muestra demanda diaria y total del periodo; el anexo documenta su evaluación recursiva. Los totales fijos del escenario anterior fueron sustituidos por manifiestos de esta ejecución.')
    p('La preparación por hora conserva su significado: promedio histórico más un margen configurable. Se distingue del modelo predictivo diario. La pestaña de predicción tiene filtros propios por sucursal y producto; reúne los dos canales. La comisión y costos sólo estiman contribución y no utilidad neta.')
    page();h('7. Reproducibilidad y conclusiones')
    p(f"Generación: {gen['segundos_generacion']:.2f} segundos. ETL: {etl['segundos_etl']:.2f} segundos. Modelado: {model['segundos_modelo']:.2f} segundos. Son mediciones de esta ejecución local, sin representar tiempos garantizados ni una comparación de escalabilidad.")
    p('La semilla y el perfil de entrada permiten regenerar los datos en el mismo entorno. El README documenta instalación, ejecución por etapas, alternativa Docker y apertura del dashboard. Los manifiestos guardan volumen, fechas, tamaños, controles y métricas. Las rutas y la orquestación se resuelven desde la ubicación del código.')
    table([['Requisito','Evidencia'],['Ingesta y procesamiento','generar_datos.py y procesar_spark.py; registros de ejecución.'],['Almacenamiento','Parquet raw, curated y gold; particiones mensuales.'],['Modelo y métricas','entrenar_modelo.py, modelo.json y pipeline serializado.'],['Visualización','app.py; manual y tablas Gold.'],['Informe técnico','Este PDF, diagrama y diccionario de datos.'],['Repositorio GitHub','Código y README preparados; publicación pendiente del equipo.'],['Video de 10 minutos','Guion por tiempos preparado; grabación y entrega pendientes.']],[155,310])
    p('Se implementó el recorrido completo desde generación hasta visualización. La conciliación evita que pedidos, líneas e inventario presenten totales incongruentes. Separar agregación y consulta mantiene el dashboard independiente del tamaño de las transacciones de entrada.')
    p('La principal limitación es la naturaleza sintética de los datos: el desempeño depende de patrones que el propio generador introduce. Como trabajo futuro se propone validar con datos reales autorizados, evaluar varias ventanas temporales, modelar faltantes y demanda censurada, incluir incertidumbre y medir escalabilidad en un clúster. No se concluye que los resultados se transfieran a sucursales reales.')
    h('Referencias técnicas')
    refstyle=ParagraphStyle(name='Ref',parent=styles['BodyES'],alignment=0)
    for text in [
        '[1] Apache Software Foundation. <link href="https://parquet.apache.org/docs/overview/" color="blue">Apache Parquet: Overview</link>.',
        '[2] Apache Spark 3.5.3. <link href="https://downloads.apache.org/spark/docs/3.5.3/sql-data-sources-parquet.html" color="blue">Parquet Files</link>.',
        '[3] PySpark 3.5.3. <link href="https://dlcdn.apache.org/spark/docs/3.5.3/api/python/reference/api/pyspark.ml.regression.RandomForestRegressor.html" color="blue">RandomForestRegressor: documentación de la API</link>.',
        '[4] INEGI. <link href="https://inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/nueva_estruc/889463924036.pdf" color="blue">Clasificación de entidades federativas y municipios, 2025</link>.'
    ]:story.append(Paragraph(text,refstyle))
    def footer(canvas,doc):
        canvas.setFont('Times-Roman',9);canvas.setFillColor(colors.grey);canvas.drawString(54,29,'Little Caesars - caso académico con datos simulados');canvas.drawRightString(558,29,str(doc.page))
    SimpleDocTemplate(str(OUT/'Informe_Tecnico_Little_Caesars_BigData.pdf'),pagesize=(612,792),rightMargin=73.5,leftMargin=73.5,topMargin=48,bottomMargin=48,title='Pipeline de Big Data para Little Caesars',author='Ángel Mauricio Sánchez Maldonado').build(story,onFirstPage=footer,onLaterPages=footer)
    (ROOT/'results/resumen_entrega.json').write_text(json.dumps({'pedidos':gen['pedidos'],'lineas':gen['detalle_pedidos'],'venta_neta_mxn':float(sales.venta_neta_mxn.sum()),'modelo_operativo':model['modelo_operativo_elegido_en_validacion'],'informe':'docs/Informe_Tecnico_Little_Caesars_BigData.pdf','pendientes':['Publicar repositorio GitHub','Grabar video de 10 minutos','Completar integrantes si corresponde']},ensure_ascii=False,indent=2))
    print('Informe creado con métricas de la ejecución.')
if __name__=='__main__':main()
