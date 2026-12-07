# Manual del dashboard

## Abrir

Desde la carpeta del proyecto instala `requirements_dashboard.txt` y ejecuta `python -m streamlit run app.py`. Abre la dirección local mostrada. La versión entregada ya incluye tablas resumidas; no necesita ejecutar Spark para consultar el dashboard.

## Filtros de ventas

Elige un mes o un rango de meses. Selecciona sucursales y canales. El gráfico mensual conserva el contexto de todos los meses para los filtros de sucursal y canal y destaca el periodo seleccionado. Una selección vacía muestra un aviso. Los importes son MXN y los datos son simulados.

## Ventas

Venta neta es subtotal menos descuentos. Pedidos cuenta cabeceras únicas. Ticket promedio es venta neta dividida entre pedidos. Contribución resta costo directo simulado y comisión de reparto supuesta del 22%; no equivale a utilidad neta. Consulta productos, sucursales, días y canales. Puedes descargar el resumen filtrado en CSV.

## Preparación por hora

Selecciona sucursal, día típico y margen adicional. El sistema divide unidades históricas entre los días del calendario seleccionado y sugiere preparación redondeada hacia arriba. Es un promedio histórico con margen; no usa el modelo predictivo. Un combo cuenta como una unidad del SKU combo.

## Inventario

Tiene filtros propios de sucursal e insumo; el canal no aplica. Presenta existencias al cierre del último mes seleccionado y consumo/merma del periodo. No sumes gramos con piezas u otras unidades. Las alertas no prueban pérdidas de ventas: el simulador permite abastecimiento extraordinario para completar consumo.

## Calidad

Muestra resultados de controles ejecutados sobre el conjunto completo. Si aparece un control incorrecto, no interpretes cifras como conciliadas; vuelve a ejecutar el ETL y revisa el registro.

## Predicción de demanda

Tiene filtros propios de municipio y producto y reúne ambos canales. Primero muestra la evaluación original de un día. Luego permite escribir cualquier cantidad entera entre 1 y 30 días, incluidos 2, 3 y 4 para el pronóstico posterior al historial simulado. Presenta total del periodo, promedio diario, fecha de mayor demanda, gráfica, tabla y descarga CSV.

El total es la suma de las estimaciones diarias del producto y sucursal seleccionados. Las cantidades decimales son demanda esperada. El horizonte de 30 días no necesariamente es un mes calendario. Las fechas no corresponden al día actual.

La evaluación multihorizonte muestra errores diarios y del total del periodo para todas las series y orígenes históricos; no cambia al elegir un producto. El selector de días sí cambia esa evaluación. La gráfica por anticipación muestra el error del día exacto. Para emitir una ventana, sólo se usa lo observado hasta su origen y las propias predicciones posteriores. Las ventanas de prueba se solapan; no son independientes.

El modelo no se reentrena al cambiar el selector. La precisión sobre datos simulados no demuestra desempeño real. Consulta `docs/Pronostico_multihorizonte.md` y el anexo PDF para el protocolo completo.

## Actualizar los datos

Detén Streamlit, ejecuta el pipeline (incluida la preparación multihorizonte) y vuelve a iniciar el dashboard para limpiar la caché. Los resúmenes y predicciones deben proceder de la misma ejecución. No edites manualmente una sola tabla Parquet o un JSON de métricas.

## Problemas frecuentes

- Falta una tabla: ejecuta el pipeline desde una copia completa o restaura el paquete entregado.
- `streamlit` no se reconoce: usa `python -m streamlit run app.py` con el entorno virtual activado.
- Falta Java: afecta al ETL/modelo; usa WSL con Java 17 o la alternativa Docker.
- Puerto ocupado: agrega `--server.port 8502` al comando de Streamlit.
- Cifras distintas al dashboard anterior: este escenario tiene más pedidos, sucursales y fechas; no debe conservar los totales de la base de 550 mil pedidos.
