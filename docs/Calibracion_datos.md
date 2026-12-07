# Calibración del escenario de Tlaxcala

Los datos siguen siendo simulados. Se ajustó el volumen para aproximar la frecuencia y ticket de la base anterior; no se validaron contra operaciones reales de Little Caesars.

| Indicador | Base anterior | Nuevo escenario |
|---|---:|---:|
| Pedidos | 550,000 | 2,200,000 |
| Sucursales | 10 | 20 |
| Días | 365 | 730 |
| Pedidos diarios por sucursal | 150.68 | 150.68 |
| Ticket medio (MXN) | 210.07 | 209.82 |

La versión de 10 millones de pedidos implicaba 684.93 pedidos por sucursal y día. Al mantener dos años se redujo el volumen a 2.2 millones; aún contiene millones de filas transaccionales entre cabeceras y detalles. Los precios son referencias constantes del catálogo, sin una inflación comercial inventada. Las cantidades por pedido se calibran para aproximar el ticket previo.

Los factores de demanda municipal son supuestos del escenario, no estimaciones basadas en población, sucursales reales ni estudios de mercado. La promoción y la estacionalidad también son simuladas.

| ID interno | Municipio | Pedidos/día | Ticket (MXN) |
|---|---|---:|---:|
| S01 | Tlaxcala | 196.17 | 209.23 |
| S02 | Apetatitlán de Antonio Carvajal | 134.88 | 209.55 |
| S03 | Chiautempan | 189.39 | 210.33 |
| S04 | Apizaco | 212.37 | 209.81 |
| S05 | Yauhquemehcan | 150.10 | 210.38 |
| S06 | Huamantla | 181.17 | 209.44 |
| S07 | Zacatelco | 163.96 | 209.78 |
| S08 | San Pablo del Monte | 172.80 | 209.37 |
| S09 | Calpulalpan | 165.01 | 209.58 |
| S10 | Tlaxco | 149.27 | 210.03 |
| S11 | Contla de Juan Cuamatzi | 143.80 | 209.95 |
| S12 | Papalotla de Xicohténcatl | 150.28 | 210.97 |
| S13 | Tetla de la Solidaridad | 135.08 | 209.56 |
| S14 | Santa Cruz Tlaxcala | 128.05 | 210.15 |
| S15 | Panotla | 121.08 | 209.68 |
| S16 | Totolac | 121.68 | 210.35 |
| S17 | Teolocholco | 120.34 | 209.39 |
| S18 | Ixtacuixtla de Mariano Matamoros | 136.28 | 210.10 |
| S19 | Nanacamilpa de Mariano Arista | 120.97 | 209.38 |
| S20 | Natívitas | 121.01 | 209.52 |

Los nombres se tomaron del catálogo de municipios de INEGI. Los IDs S01-S20 son claves internas, no claves oficiales.
Fuente: https://inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/nueva_estruc/889463924036.pdf

Para reproducir: `python src/verificar_calibracion.py`.