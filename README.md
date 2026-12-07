# Little Caesars Tlaxcala: análisis de ventas y predicción de demanda

Proyecto final de Big Data

**Institución:** Instituto Politécnico Nacional — Unidad profesional interdisciplinaria de ingieniería campus tlaxcala, Licenciatura en Ciencia de Datos.

**Integrantes:**

- Ángel Mauricio Sánchez Maldonado.
- Laurette Hernandez Toquiantzi.
- Jesús Miguel Fuentes Cortes.

## 1. Objetivo

Construir un pipeline reproducible que transforme millones de transacciones en información útil para analizar ventas, consultar inventarios, orientar la preparación por hora y estimar la demanda diaria de productos por sucursal.

## 2. Dataset

| Característica | Valor |
|---|---:|
| Pedidos | 2,200,000 |
| Líneas de detalle | 3,300,218 |
| Sucursales simuladas | 20 |
| Productos (SKU) | 40 |
| Insumos | 21 |
| Periodo | 01/11/2024–31/10/2026 |
| Días | 730 |
| Registros de inventario diario | 306,600 |
| Semilla predeterminada | 20261206 |

Se trata de un conjunto sintetico y representa lademanda por sucursal, patrones semanales y anuales, promociones y variación diaria. Estos factores son supuestos del escenario. Los pedidos se relacionan con su detalle, catálogo, consumo de insumos e inventario.

## 3. Arquitectura

1. **Generación e ingesta:** Python, NumPy, pandas y PyArrow producen transacciones y dimensiones en Parquet.
2. **Procesamiento:** Spark SQL lee los datos, valida claves e importes, realiza cruces y construye agregaciones.
3. **Almacenamiento:** las capas `raw`, `curated` y `gold` conservan datos de entrada, datos procesados y tablas analíticas.
4. **Modelado:** Spark MLlib entrena un Random Forest para la demanda diaria por sucursal y producto.
5. **Pronóstico:** se calculan estimaciones recursivas para horizontes de 1 a 30 días.
6. **Visualización:** Streamlit y Plotly presentan indicadores, filtros, gráficos, tablas y descargas CSV.

La configuración predeterminada de Spark es `local[4]`, con 3 GB para el driver. El proyecto usa almacenamiento local; no requiere iniciar HDFS, Hive ni YARN. El dashboard consulta resúmenes y predicciones guardadas, evitando procesar todas las transacciones en cada interacción.

## 4. Estructura del proyecto

| Ruta | Contenido |
|---|---|
| `app.py` | Aplicación Streamlit. |
| `ejecutar_pipeline.py` | Ejecución secuencial de las etapas. |
| `src/` | Generación, ETL, controles, entrenamiento y pronóstico. |
| `tests/` | Verificaciones de datos, municipios y horizontes. |
| `data/seed/` | Catálogos, parámetros y dimensiones de entrada. |
| `data/raw/` | Datos generados, particionados por año y mes. |
| `data/curated/` | Datos procesados e inventario. |
| `data/gold/` | Agregados, panel diario y predicciones. |
| `models/` | Modelo entrenado y archivos para inferencia. |
| `results/` | Métricas, manifiestos y resultados de verificaciones. |
| `docs/` | Documentación técnica, manual y gráficos. |

El repositorio puede distribuir el código y el generador sin incluir todos los datos producidos. La disponibilidad de `data/gold/` y de las predicciones determina si se puede abrir directamente el dashboard o si primero debe ejecutarse el pipeline.

## 5. Requisitos

### Para consultar el dashboard

- Python 3.12.
- Dependencias de `requirements_dashboard.txt`.
- Datos analíticos y predicciones ya generados.

No se necesita Java para consultar las salidas con el dashboard.

### Para ejecutar el pipeline completo

- Python 3.12.
- Java 11, utilizado en la ejecución documentada de Ubuntu.
- Dependencias de `requirements_versiones_probadas.txt`, que incluye PySpark 3.5.3.
- Se sugieren 16 GB de RAM y espacio libre para datos, dependencias y archivos temporales.

La ejecución completa documentada se realizó en Ubuntu. En Windows se proporciona la instalación del dashboard con PowerShell; para reproducir el procesamiento Spark se recomienda utilizar Ubuntu mediante WSL2 y seguir las instrucciones de Linux dentro de esa terminal. No se presenta una ejecución nativa de Spark en Windows como validada.

## 6. Instalación y ejecución en Linux / Ubuntu

Descomprime o clona el proyecto. Abre una terminal en la carpeta que contiene `app.py` y `ejecutar_pipeline.py`. Los comandos siguientes se ejecutan desde esa carpeta.

### 6.1 Crear el entorno

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

Si Ubuntu indica que falta el módulo `venv`, instala el paquete correspondiente a tu Python; para Python 3.12:

```bash
sudo apt update
sudo apt install python3.12-venv
```

### 6.2 Elegir la instalación

Para consultar únicamente el dashboard con salidas disponibles:

```bash
python -m pip install -r requirements_dashboard.txt
```

Para generar, procesar y entrenar:

```bash
sudo apt install openjdk-11-jdk
java -version
python -m pip install --timeout 1000 --retries 10 -r requirements_versiones_probadas.txt
python -c "import pyspark; print(pyspark.__version__)"
```

Si Java 11 no está disponible en los repositorios de la distribución, instala un JDK compatible con Spark 3.5.3 y configura `JAVA_HOME` con su ubicación real. No es necesario instalar Java de nuevo si `java -version` ya muestra la instalación requerida.

### 6.3 Abrir el dashboard

Con los datos analíticos y predicciones disponibles:

```bash
python -m streamlit run app.py
```

Abre la dirección que muestre Streamlit, normalmente `http://localhost:8501`. Mantén la terminal abierta mientras consultas la aplicación. Para detenerla, presiona `Ctrl+C`.

En sesiones posteriores:

```bash
source .venv/bin/activate
python -m streamlit run app.py
```

## 7. Instalación y ejecución en Windows

### 7.1 Dashboard con PowerShell

Instala Python 3.12 y abre PowerShell en la carpeta del proyecto. Los comandos utilizan directamente el intérprete del entorno, por lo que no es necesario cambiar la política de ejecución para activarlo.

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements_dashboard.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abre la URL indicada por Streamlit. Para iniciar la aplicación en otra ocasión:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Si `py` no está disponible, verifica la instalación de Python y utiliza `python` en su lugar, comprobando antes su versión.

### 7.2 Pipeline completo con Ubuntu en WSL2

Si ya cuentas con Ubuntu en WSL2, abre su terminal. Si necesitas instalarlo, desde una terminal de Windows con permisos de administrador:

```powershell
wsl --install -d Ubuntu
```

Completa la instalación y el reinicio si Windows lo solicita. Copia o clona el proyecto dentro de tu carpeta personal de Ubuntu y sigue la sección 6. Crea allí un entorno `.venv` nuevo: los entornos de Windows y Linux no se comparten.

Ejecuta los comandos del pipeline de la sección 8 dentro de Ubuntu, no en PowerShell. El dashboard puede abrirse desde el navegador de Windows mediante la dirección local que muestre la terminal.

## 8. Ejecutar el pipeline

Activa el entorno Linux con todas las dependencias. Hay dos formas de iniciar según los datos disponibles.

### 8.1 Generar y procesar desde los archivos de entrada

En una copia de trabajo que contenga código y `data/seed/`, sin salidas generadas:

```bash
python ejecutar_pipeline.py --pedidos 2200000
```

El orquestador ejecuta generación, ETL, verificación de calibración, entrenamiento, preparación del pronóstico y creación del informe programático. Se detiene si una etapa falla.

El generador evita sobrescribir un conjunto de pedidos existente. Para realizar otra generación, utiliza una carpeta de trabajo independiente con el código y `data/seed/`, sin `data/raw/`, `data/curated/`, `data/gold/`, `models/` ni resultados generados. Conserva los archivos de entrada de `data/seed/`.

### 8.2 Procesar datos raw disponibles

Si ya están disponibles los datos de `data/raw/`:

```bash
python ejecutar_pipeline.py --omitir-generacion
```

Esta opción omite solo la generación; vuelve a ejecutar las demás etapas. No es necesaria para abrir un dashboard cuyas salidas ya están completas.

### 8.3 Ejecutar cada etapa por separado

Respeta el orden y espera a que termine cada comando:

```bash
python src/generar_datos.py --pedidos 2200000 --semilla 20261206
python src/procesar_spark.py
python src/verificar_calibracion.py
python src/entrenar_modelo.py
python src/preparar_multihorizonte.py
python src/crear_informe.py
```

Omite el primer comando si los datos raw ya existen. Después, abre la aplicación:

```bash
python -m streamlit run app.py
```

`crear_informe.py` produce el informe PDF programático en `docs/`. El informe Springer se entrega como un proyecto LaTeX separado y se compila desde su archivo `main.tex`.

## 9. Verificar los resultados

Una vez finalizadas todas las etapas:

```bash
python tests/verificar_entrega.py
python tests/verificar_multihorizonte.py
python tests/verificar_municipios.py
```

| Verificación | Controles |
|---|---:|
| Datos, conciliación, panel y métricas | 21 |
| Pronóstico de 1 a 30 días y recursión | 43 |
| Municipios y consistencia de tablas | 11 |
| **Total** | **75** |

Los controles verifican propiedades concretas de datos y resultados; no equivalen a una validación comercial de ventas reales. Para documentar la ejecución, conserva las capturas del cierre de las etapas y las métricas registradas en `results/`.

## 10. Uso del dashboard

| Pestaña | Función |
|---|---|
| Ventas | Consulta de venta neta, pedidos, ticket, contribución estimada, productos, municipios y canales. |
| Preparación por hora | Consulta de demanda histórica horaria y sugerencias con margen configurable. |
| Inventario | Consulta de existencias, consumo y niveles mínimos de insumos. |
| Calidad de datos | Revisión de indicadores y controles del procesamiento. |
| Predicción de demanda | Selección de municipio, producto y horizonte de 1 a 30 días. |

En Ventas se selecciona un mes o un rango de meses, sucursales y canales. La serie contextual permite contrastar la selección con el historial disponible.

En Predicción se elige el municipio, el SKU y el número de días. Se puede escribir cualquier entero de 1 a 30, por ejemplo 2, 3, 4, 7, 14 o 30. La aplicación muestra el detalle diario, el total esperado del periodo, la media, el máximo y la descarga CSV. La predicción reúne ambos canales y tiene filtros propios; cambiar el mes de Ventas no cambia el inicio del pronóstico.

El historial termina el 31/10/2026. El pronóstico disponible corresponde al 01/11/2026–30/11/2026; sus fechas se refieren al escenario simulado, no a la fecha actual. Treinta días es un horizonte de días consecutivos y no una selección de cualquier mes calendario.

## 11. Modelo y evaluación

Se utiliza un Random Forest de Spark MLlib con 32 árboles. Las variables incluyen municipio y producto codificados, calendario, promoción programada, rezagos de uno y siete días y promedios históricos de siete y veintiocho días.

| Conjunto | Periodo |
|---|---|
| Entrenamiento inicial | 29/11/2024–30/06/2026 |
| Validación | 01/07/2026–31/08/2026 |
| Prueba | 01/09/2026–31/10/2026 |

Se comparan profundidades de 8 y 12 en validación. El modelo seleccionado se ajusta con datos hasta el 31/08/2026 y se contrasta con un baseline semanal.

Resultados de la prueba de un día sobre 48,800 observaciones:

| Modelo | MAE (unidades) | RMSE (unidades) |
|---|---:|---:|
| Random Forest | 1.8274 | 3.2873 |
| Baseline semanal | 2.4845 | 4.5402 |

La reducción de RMSE es aproximadamente 27.60 %. Esta evaluación incorpora el historial observado disponible antes de cada día pronosticado.

Para horizontes de varios días, los árboles se exportan para inferencia NumPy contrastada con Spark. Las predicciones alimentan los siguientes rezagos y promedios sin incorporar ventas observadas posteriores al origen. Se evalúan 32 fechas de origen con ventanas completas de 30 días. Las métricas de este protocolo se registran por horizonte y no se confunden con la prueba de un día.

Las ventanas históricas se solapan. Los datos sintéticos, los supuestos de demanda y la posible acumulación de error limitan la interpretación de resultados a operaciones reales. La contribución estimada tampoco representa utilidad neta: no incorpora todos los gastos de un negocio.

## 12. Solución de problemas

### No se encuentra requirements o app.py

Comprueba que la terminal esté en la raíz del proyecto.

Linux:

```bash
pwd
ls
```

PowerShell:

```powershell
Get-Location
Get-ChildItem
```

### No se encuentra pyspark o streamlit

Utiliza el intérprete del entorno donde instalaste las dependencias. En Linux activa `.venv`; en Windows utiliza `.\.venv\Scripts\python.exe`. No se necesita instalar `spark-submit` globalmente para ejecutar los scripts Python de este proyecto.

### La descarga de PySpark se interrumpe

Desde el entorno Linux, reintenta con mayor tiempo de espera:

```bash
python -m pip install --timeout 1000 --retries 10 -r requirements_versiones_probadas.txt
```

### El driver de Spark no puede asignar una dirección

`src/common.py` fija la dirección del driver y el sistema de archivos local. Comprueba que ejecutas los scripts de este proyecto. Como ajuste adicional en la terminal Linux:

```bash
export SPARK_LOCAL_IP=127.0.0.1
export PYSPARK_PYTHON="$(pwd)/.venv/bin/python"
```

### El dashboard indica archivos faltantes

Si existe `data/raw/`, ejecuta el pipeline con `--omitir-generacion`. Si solo cuentas con código y archivos seed, genera el conjunto completo. Abrir Streamlit no crea automáticamente el dataset ni entrena el modelo.

### El puerto está ocupado

Detén la instancia que ya no utilices con `Ctrl+C` o selecciona otro puerto:

```bash
python -m streamlit run app.py --server.port 8502
```

### Advertencia de biblioteca nativa de Hadoop

Una advertencia aislada no implica que la ejecución haya fallado. Revisa si la etapa termina o si aparece una excepción. La configuración local no requiere iniciar los servicios Hadoop de otras instalaciones.

## 13. Entregables académicos

- **Informe técnico:** problema, arquitectura, dataset, procesamiento, almacenamiento, modelo, métricas, visualización y conclusiones.
- **Repositorio:** código organizado, este README, archivos de entrada y generador del dataset.
- **Video de diez minutos:** explicación del pipeline y demostración de las pestañas del dashboard.

Los resultados de ejecución y pruebas se encuentran en `results/`. La documentación complementaria y el guion de video se encuentran en `docs/`.
