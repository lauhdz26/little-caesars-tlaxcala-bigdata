# Guion de video - 10 minutos

La grabación está pendiente. Usen los resultados reales del paquete; no inventen cifras. Si son tres integrantes, distribuyan 0:00-3:20, 3:20-6:40 y 6:40-10:00. No es obligatorio hablar exactamente el mismo tiempo.

| Tiempo | Mostrar | Explicación |
|---|---|---|
| 0:00-0:45 | Portada del informe y objetivo | Caso académico de una pizzería; problema de planear demanda y revisar inventario. Datos simulados. |
| 0:45-1:30 | Arquitectura | Generador, Parquet, Spark SQL, MLlib y dashboard. Separación entre procesamiento y consulta. |
| 1:30-2:20 | `generacion.json` y particiones de `data/raw/pedidos` | 2.2 millones de pedidos, líneas de detalle, 20 sucursales, 40 productos, 730 días y tamaño medido. Semilla y factores del generador. |
| 2:20-3:20 | `generar_datos.py` y README | Generación por mes, claves únicas, variaciones de demanda y ruta para reproducir. No ejecutar toda la generación durante el video. |
| 3:20-4:20 | `procesar_spark.py` y `etl.json` | Ingesta, tipado, joins, agregación y controles de importes, claves y balance de inventario. |
| 4:20-5:00 | Carpetas raw, curated y gold | Parquet columnar, Snappy, particiones y resúmenes. Spark corre localmente; no afirmar que se usó un clúster. |
| 5:00-6:00 | `entrenar_modelo.py` | Objetivo diario por sucursal-SKU; rezagos, promedios pasados y promoción programada. Separación cronológica. |
| 6:00-6:40 | `modelo.json` | Comparar MAE y RMSE con baseline; explicar si mejora y cuánto. El modelo operativo se elige con validación, no con prueba. |
| 6:40-7:35 | Dashboard, pestaña Ventas | Cambiar mes, sucursal y canal; explicar venta neta, ticket y contribución estimada. |
| 7:35-8:10 | Preparación por hora e Inventario | Elegir día/hora e insumo. La guía por hora es promedio histórico; la predicción ML es diaria. |
| 8:10-9:15 | Predicción y Calidad | Seleccionar sucursal/producto; comparar observado, RF y baseline. Mostrar pronóstico del día posterior al historial y controles de calidad. |
| 9:15-10:00 | README, repositorio y conclusión | Instrucciones, generador y limitaciones. Pendiente validar con datos reales, medir escalabilidad en clúster y ampliar horizonte. |

Antes de grabar: iniciar el dashboard, abrir los archivos, ocultar datos personales de otras ventanas y verificar micrófono. Grabar pantalla y voz. Entregar el archivo o enlace según indique el docente. El enlace de GitHub debe ser el del repositorio que publique el equipo.
