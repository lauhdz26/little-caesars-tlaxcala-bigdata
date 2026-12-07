# Diccionario de datos del escenario de Tlaxcala

Datos simulados. Importes en MXN de referencia constante.

## pedidos

| Campo | Tipo |
|---|---|
| pedido_id | int64 |
| fecha | date32[day] |
| dia_semana | string |
| hora | string |
| sucursal_id | string |
| canal | string |
| forma_pago | string |
| unidades | int32 |
| subtotal_mxn | double |
| descuento_mxn | double |
| total_productos_mxn | double |
| promocion | int32 |
| origen_dato | string |

## detalle_pedidos

| Campo | Tipo |
|---|---|
| pedido_id | int64 |
| producto_id | string |
| cantidad | int32 |
| precio_unitario_mxn | double |
| importe_linea_mxn | double |
| origen_dato | string |

## catalogo

| Campo | Tipo |
|---|---|
| producto_id | string |
| producto | string |
| categoria | string |
| precio_base_mostrador_mxn | double |
| precio_base_app_mxn | double |
| costo_directo_unitario_simulado_mxn | double |

## sucursales

| Campo | Tipo |
|---|---|
| sucursal_id | string |
| nombre | string |
| clave_municipio_inegi | string |
| factor_demanda_simulado | double |
| apertura | string |
| cierre | string |
| origen_dato | string |

## calendario

| Campo | Tipo |
|---|---|
| fecha | timestamp[us] |
| sucursal_id | string |
| promocion | int32 |
| mes | string |

## insumos

| Campo | Tipo |
|---|---|
| insumo_id | string |
| unidad | string |
| costo_unitario_insumo_mxn | double |

## consumo_por_producto

| Campo | Tipo |
|---|---|
| producto_id | string |
| insumo_id | string |
| cantidad_por_unidad | int64 |

## Relaciones y significado

- `pedido_id`: identificador interno único de cabecera, referenciado por sus líneas.
- `producto_id`: SKU del catálogo; un combo cuenta como un SKU.
- `sucursal_id`: clave interna S01-S20; `nombre` es el municipio usado como nombre de sucursal simulada.
- `clave_municipio_inegi`: clave municipal oficial de tres dígitos; la entidad es Tlaxcala (29). No confundir con S01-S20.
- `factor_demanda_simulado`: ponderación del generador; no procede de población ni ventas reales.
- `origen_dato`: identifica datos simulados.
- `promocion`: calendario programado del simulador, supuesto conocido al pronosticar.
- `anio` y `mes_num`: particiones raw; `mes` es YYYY-MM en curated/gold.
- `consumo_por_producto` incluye el consumo de combos; no expandirlos dos veces.

## Salidas

- `gold/ventas`, `productos`, `dias`, `productos_hora`: agregados de Spark para el dashboard.
- `gold/inventario`: resumen mensual y cierre por sucursal e insumo; no sumar distintas unidades.
- `gold/demanda_diaria`: panel completo día-sucursal-SKU con ceros explícitos.
- `gold/features`: calendario, rezagos y promedios que excluyen el día objetivo.
- `gold/predicciones_prueba`: evaluación de un día con historial actualizado diariamente.
- `gold/pronostico_siguiente_dia`: primer día futuro posterior al historial simulado.
- `gold/pronostico_multihorizonte`: días 1 a 30, RF recursivo y baseline repetido.
- `gold/backtest_multihorizonte`: predicciones y observados de las ventanas de prueba por fecha de origen.
- `gold/metricas_multihorizonte`: errores diarios y de total para cada entero de 1 a 30.
- `gold/metricas_por_anticipacion`: errores del día exacto según anticipación.
- `results/calibracion.json`: comparación de volumen y ticket con el caso anterior.

Parquet no impone claves foráneas: las relaciones se comprueban en el ETL.