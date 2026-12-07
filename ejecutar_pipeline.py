"""Orquestador local. Ejecutar desde cualquier directorio."""
import argparse,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--pedidos',type=int,default=2_200_000);p.add_argument('--omitir-generacion',action='store_true');a=p.parse_args()
steps=[] if a.omitir_generacion else [('generar_datos.py',['--pedidos',str(a.pedidos)])]
steps += [('procesar_spark.py',[]),('verificar_calibracion.py',[]),('entrenar_modelo.py',[]),('preparar_multihorizonte.py',[]),('crear_informe.py',[])]
for name,args in steps:
    print(f'\nEjecutando {name}',flush=True)
    subprocess.run([sys.executable,str(ROOT/'src'/name),*args],cwd=ROOT,check=True)
print('Pipeline terminado. Inicia: python -m streamlit run app.py')
