# Pronóstico de 1 a 30 días

La versión ampliada conserva el modelo de Spark MLlib y el dashboard anterior. Se incorpora un campo numérico que admite todos los enteros de 1 a 30 días, gráfica diaria, total del periodo, promedio diario, día de mayor demanda y descarga CSV.

## Generación

Con el entorno virtual activado y desde la raíz del proyecto:

```bash
python src/preparar_multihorizonte.py
python tests/verificar_multihorizonte.py
python -m streamlit run app.py
```

No requiere regenerar pedidos, repetir el ETL ni reentrenar el Random Forest. El nuevo archivo `common.py` fija disco local y dirección 127.0.0.1 para la ejecución local, evitando heredar HDFS de las prácticas. Si se inicia otra terminal, activar nuevamente el entorno con `source ~/Escritorio/.venv/bin/activate`.

La preparación usa Spark para cargar el modelo y comprobar su equivalencia, y NumPy para aplicar los mismos árboles de forma recursiva. No se entrena otro modelo. Los valores de los árboles y sus reglas se conservan. Hay verificaciones contra Spark tanto en entradas históricas como recursivas.

Cada día pronosticado se incorpora como estimación a los rezagos y promedios de los siguientes días. No se introduce demanda real posterior a la fecha de origen. El baseline repite la última semana observada para todos los pasos. Se asume conocido el calendario de promociones programadas del simulador.

## Evaluación

Se conservan los hiperparámetros y el modelo elegidos con la validación original de un día. No se ajustan usando esta evaluación adicional. Se consideran todos los orígenes diarios posteriores al entrenamiento final que permiten observar 30 días de prueba completos.

Para el historial entregado: 32 orígenes entre el 31 de agosto y el 1 de octubre de 2026, 800 series (20 sucursales por 40 SKU), 30 días por origen y 768,000 predicciones diarias. Las ventanas se solapan, por lo que sus errores no son independientes.

La tabla global presenta dos evaluaciones para cada horizonte entero de 1 a 30:

- MAE/RMSE diario: sobre todos los días incluidos en el periodo.
- MAE/RMSE del total: sobre la suma del periodo por sucursal-SKU-origen.

La gráfica por anticipación evalúa el error del día exacto (por ejemplo, día 30), mientras que la tabla de 30 días evalúa todos los días 1 a 30. No deben confundirse ambas medidas ni compararse directamente con la prueba original de un día, que empleaba otro protocolo y fechas.

Un modelo puede tener menor error diario y mayor error del total. El dashboard muestra ambas medidas; no afirma una mejora universal ni selecciona por los resultados de prueba. No se entregan intervalos de confianza.

## Archivos nuevos

- `data/gold/pronostico_multihorizonte`: 30 días por sucursal y producto.
- `data/gold/backtest_multihorizonte`: observados y predicciones por origen.
- `data/gold/metricas_multihorizonte`: errores diarios y de total de periodo.
- `data/gold/metricas_por_anticipacion`: errores por día exacto de anticipación.
- `results/multihorizonte.json`: protocolo, fechas, controles y métricas.
- `docs/Anexo_Pronostico_30_Dias.pdf`: anexo reproducible del reporte.

Las tablas originales de prueba de un día y sus métricas se conservan. Los datos son simulados; no se afirma precisión sobre sucursales reales. El futuro se calcula después del último día del historial simulado, no después de la fecha actual. Treinta días no siempre equivalen a un mes calendario.

## Capturas para el reporte

1. Salida de `preparar_multihorizonte.py` con comparación de métricas y fechas.
2. Salida de `verificar_multihorizonte.py`.
3. Pestaña Predicción de demanda con horizonte de 7 días.
4. La misma pestaña con horizonte de 30 días, total del periodo y gráfica.
5. Tabla de evaluación multihorizonte y gráfica de error por anticipación.

Título sugerido: Extensión del pronóstico de demanda a varios horizontes.

Texto sugerido: Se amplió el modelo existente mediante un procedimiento recursivo que emplea las estimaciones de días anteriores para construir los rezagos y promedios necesarios en los siguientes pasos. Se incorporaron horizontes de hasta 30 días, su visualización y descarga, y una evaluación histórica por periodo sin introducir ventas observadas posteriores al origen de cada pronóstico.
