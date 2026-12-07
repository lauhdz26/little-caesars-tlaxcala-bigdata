from pathlib import Path
import math
import json
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Little Caesars · ventas e inventario", page_icon="🍕", layout="wide")
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "gold"
LOGO = ROOT / "logo_little_caesars.webp"
ORANGE, RED, INK = "#F47721", "#C8102E", "#202124"
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DAYS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

st.markdown(f"""
<style>
:root{{--lc-orange:{ORANGE};--lc-red:{RED};--lc-ink:{INK}}}
.stApp{{background:linear-gradient(180deg,#fff5eb 0,#fff 300px);color:var(--lc-ink)}}
.block-container{{padding-top:1rem;padding-bottom:2rem;max-width:1500px}}
[data-testid="stMetric"]{{background:#fff;border:1px solid #f0ddcc;border-top:4px solid var(--lc-orange);padding:13px 17px;border-radius:12px;box-shadow:0 2px 12px #4b25100a}}
[data-testid="stMetricLabel"] p{{color:#6b5547;font-weight:600}}
.stTabs [aria-selected="true"]{{border-bottom-color:var(--lc-red)!important;color:var(--lc-red)!important}}
[data-testid="stAlert"]{{border-radius:10px}}
.hero{{background:linear-gradient(105deg,{ORANGE},#ff8b2b);border-radius:18px;padding:17px 22px;margin:0 0 12px;color:#fff;box-shadow:0 6px 22px #a6411722}}
.hero small{{font-weight:700;letter-spacing:.12em;text-transform:uppercase;opacity:.95}}
.hero h1{{color:#fff;font-size:clamp(1.8rem,3vw,2.6rem);margin:.15rem 0}}
.hero p{{margin:0;color:#fff;opacity:.95}}
</style>""", unsafe_allow_html=True)

@st.cache_data(show_spinner="Cargando resúmenes optimizados…")
def load_summaries():
    # No carga pedidos.csv ni detalle_pedidos.csv en cada inicio.
    needed=[DATA / x for x in ["ventas","productos","dias","productos_hora","inventario","calidad.parquet"]]
    if not all(p.exists() for p in needed):
        st.error("Primero ejecuta el pipeline: python ejecutar_pipeline.py")
        st.stop()
    return tuple(pd.read_parquet(p) for p in needed)

sales, products, weekdays, hourly_products, inventory, checks = load_summaries()
months = sorted(sales.mes.unique())
branches = sorted(sales.sucursal.unique())
channels = sorted(sales.canal.unique())

def month_label(month_code):
    year, number = month_code.split("-")
    return f"{MONTHS_ES[int(number)-1].capitalize()} {year}"

# Brand-led header with the user-supplied logo.
logo_col, title_col = st.columns([1, 4])
with logo_col:
    st.image(str(LOGO), width=215)
with title_col:
    st.markdown("<div class='hero'><small>Tablero académico · Tlaxcala</small><h1>Ventas, preparación e inventario</h1><p>Consulta la demanda por mes, sucursal, canal, producto y hora.</p></div>", unsafe_allow_html=True)
st.warning("Escenario con datos simulados; no representa ventas reales ni resultados oficiales de Little Caesars.", icon="⚠️")

# One common time selector: one month (e.g., enero de 2026) or an inclusive month range.
st.markdown("### Elige el periodo y los filtros de venta")
p1,p2,p3=st.columns([1.25,1.25,2])
with p1:
    period_mode=st.radio("Periodo",["Un solo mes","Rango de meses"],horizontal=True,key="period_mode")
if period_mode=="Un solo mes":
    with p2:
        one_month=st.selectbox("Mes",months,index=months.index("2026-01") if "2026-01" in months else 0,format_func=month_label,key="single_month")
    selected_months=[one_month]
else:
    r1,r2=st.columns(2)
    with r1:
        month_from=st.selectbox("Desde",months,index=0,format_func=month_label,key="range_from")
    with r2:
        month_to=st.selectbox("Hasta",months,index=len(months)-1,format_func=month_label,key="range_to")
    if month_from>month_to:
        month_from,month_to=month_to,month_from
    selected_months=[m for m in months if month_from<=m<=month_to]
with p3:
    selected_branches=st.multiselect("Sucursal(es) para ventas y preparación",branches,default=branches,key="sales_branches")
selected_channels=st.multiselect("Canal(es) para ventas y preparación",channels,default=channels,key="sales_channels")
start_month,end_month=selected_months[0],selected_months[-1]
st.caption(f"Periodo aplicado: **{month_label(start_month)}**" if len(selected_months)==1 else f"Periodo aplicado: **{month_label(start_month)} a {month_label(end_month)}**. El filtro de canal aplica a ventas y preparación; inventario no incluye canal.")

sales_tab, prep_tab, inventory_tab, quality_tab, model_tab=st.tabs(["📊 Ventas","⏰ Preparación por hora","📦 Inventario","✅ Calidad de datos","🔮 Predicción de demanda"])

with sales_tab:
    st.subheader("Resumen de ventas")
    selected=sales[sales.mes.isin(selected_months)&sales.sucursal.isin(selected_branches)&sales.canal.isin(selected_channels)].copy()
    if selected.empty:
        st.info("No hay ventas con esos filtros. Selecciona al menos una sucursal y un canal.")
    else:
        net=selected.venta_neta_mxn.sum(); n_orders=selected.pedidos.sum(); contrib=selected.contribucion_mxn.sum()
        margin=contrib/net if net else 0
        a,b,c,d=st.columns(4)
        a.metric("Venta neta",f"${net:,.2f}",help="Subtotal de productos menos descuentos.")
        b.metric("Pedidos únicos",f"{n_orders:,.0f}")
        c.metric("Ticket promedio",f"${net/n_orders:,.2f}" if n_orders else "$0.00",help="Venta neta ÷ pedidos únicos.")
        d.metric("Contribución estimada",f"${contrib:,.2f}",f"Margen estimado: {margin:.1%}",help="Resta costo directo simulado y comisión app estimada. No es utilidad neta.")
        if len(selected_channels)==1 and selected_channels[0]=="App de reparto":
            st.success(f"App de reparto: {n_orders:,.0f} pedidos en la selección.",icon="🛵")
        by_month=selected.groupby("mes",as_index=False).agg(venta_neta_mxn=("venta_neta_mxn","sum"),pedidos=("pedidos","sum"))
        annual_context=sales[sales.sucursal.isin(selected_branches)&sales.canal.isin(selected_channels)].groupby("mes",as_index=False).venta_neta_mxn.sum()
        annual_context["mes_etiqueta"]=annual_context.mes.map(lambda m:f"{MONTHS_ES[int(m[-2:])-1][:3].capitalize()} {m[2:4]}")
        annual_context["mes_completo"]=annual_context.mes.map(month_label)
        annual_context["seleccionado"]=annual_context.mes.isin(selected_months)
        annual_context["estado_periodo"]=annual_context.seleccionado.map({True:"Mes o rango seleccionado",False:"Mes de referencia"})
        product_sel=products[products.mes.isin(selected_months)&products.sucursal.isin(selected_branches)&products.canal.isin(selected_channels)]
        days_sel=weekdays[weekdays.mes.isin(selected_months)&weekdays.sucursal.isin(selected_branches)&weekdays.canal.isin(selected_channels)]
        left,right=st.columns(2)
        with left:
            fig=go.Figure()
            fig.add_trace(go.Scatter(
                x=annual_context.mes_etiqueta,y=annual_context.venta_neta_mxn,
                customdata=annual_context[["mes_completo","estado_periodo"]],
                mode="lines+markers",name="Venta neta",
                line=dict(color=ORANGE,width=2.5),
                marker=dict(size=10,color=[RED if chosen else "#F5B16B" for chosen in annual_context.seleccionado],line=dict(color="white",width=1)),
                hovertemplate="%{customdata[0]}<br>Venta neta: $%{y:,.2f}<br>%{customdata[1]}<extra></extra>"))
            fig.update_layout(title="Venta neta mensual · contexto anual",xaxis_title="Mes",yaxis_title="Venta neta (MXN)",margin=dict(l=10,r=10,t=58,b=35),yaxis_tickprefix="$",yaxis_tickformat=",.0f",xaxis=dict(type="category",categoryorder="array",categoryarray=annual_context.mes_etiqueta.tolist(),tickangle=-35))
            st.plotly_chart(fig,width="stretch")
            st.caption("Se muestran todos los meses del año; los puntos rojos corresponden al mes o rango elegido. Las demás cifras de Ventas sí usan solo el periodo filtrado.")
        with right:
            top=product_sel.groupby("producto",as_index=False).venta_neta_mxn.sum().nlargest(10,"venta_neta_mxn").sort_values("venta_neta_mxn")
            fig=px.bar(top,x="venta_neta_mxn",y="producto",orientation="h",title="Productos con más venta neta",labels={"producto":"Producto","venta_neta_mxn":"Venta neta (MXN)"},color_discrete_sequence=[ORANGE])
            fig.update_layout(margin=dict(l=10,r=10,t=52,b=10),xaxis_tickprefix="$",xaxis_tickformat=",.0f")
            st.plotly_chart(fig,width="stretch")
        left,right=st.columns(2)
        with left:
            by_branch=selected.groupby("sucursal",as_index=False).venta_neta_mxn.sum().sort_values("venta_neta_mxn")
            fig=px.bar(by_branch,x="venta_neta_mxn",y="sucursal",orientation="h",title="Venta neta por sucursal",labels={"sucursal":"Sucursal","venta_neta_mxn":"Venta neta (MXN)"},color_discrete_sequence=[RED])
            fig.update_layout(margin=dict(l=10,r=10,t=52,b=10),xaxis_tickprefix="$",xaxis_tickformat=",.0f")
            st.plotly_chart(fig,width="stretch")
        with right:
            day_order=DAYS_ES
            by_day=days_sel.groupby("dia_semana",as_index=False).pedidos.sum()
            by_day["dia_semana"]=pd.Categorical(by_day.dia_semana,day_order,ordered=True)
            by_day=by_day.sort_values("dia_semana")
            fig=px.bar(by_day,x="dia_semana",y="pedidos",title="Pedidos por día de la semana",labels={"dia_semana":"Día","pedidos":"Pedidos"},color_discrete_sequence=[ORANGE])
            fig.update_layout(margin=dict(l=10,r=10,t=52,b=10),yaxis_tickformat=",")
            st.plotly_chart(fig,width="stretch")
        st.subheader("Comparación por canal")
        by_channel=selected.groupby("canal",as_index=False).agg(pedidos=("pedidos","sum"),venta_neta_mxn=("venta_neta_mxn","sum"),contribucion_mxn=("contribucion_mxn","sum"))
        by_channel["ticket_promedio_mxn"]=by_channel.venta_neta_mxn/by_channel.pedidos
        by_channel["margen_estimado"]=by_channel.contribucion_mxn/by_channel.venta_neta_mxn
        st.dataframe(by_channel.rename(columns={"canal":"Canal","pedidos":"Pedidos","venta_neta_mxn":"Venta neta MXN","ticket_promedio_mxn":"Ticket promedio MXN","contribucion_mxn":"Contribución estimada MXN","margen_estimado":"Margen estimado"}).style.format({"Venta neta MXN":"${:,.2f}","Ticket promedio MXN":"${:,.2f}","Contribución estimada MXN":"${:,.2f}","Margen estimado":"{:.1%}"}),width="stretch",hide_index=True)
        export=by_month.rename(columns={"mes":"Mes","venta_neta_mxn":"Venta neta MXN","pedidos":"Pedidos"})
        st.download_button("Descargar ventas filtradas (CSV)",export.to_csv(index=False).encode("utf-8-sig"),"ventas_filtradas.csv","text/csv")
        with st.expander("Cómo se calculan los indicadores"):
            st.markdown("- **Venta neta:** subtotal menos descuentos.\n- **Ticket promedio:** venta neta dividida entre pedidos únicos.\n- **Contribución estimada:** venta neta menos costo directo simulado y comisión de app estimada al 22%.\n- No incluye renta, nómina, impuestos ni otros gastos fijos.")

with prep_tab:
    st.subheader("¿Qué conviene preparar antes de cada hora?")
    st.write("La estimación usa las unidades vendidas en el mismo mes, sucursal, canal y día de semana. El buffer añade un margen que puedes ajustar.")
    if not selected_branches or not selected_channels:
        st.info("Selecciona al menos una sucursal y un canal en los filtros superiores.")
    else:
        p1,p2,p3=st.columns([1.4,1.2,1])
        with p1:
            plan_branch=st.selectbox("Sucursal que quieres planear",selected_branches,key="plan_branch")
        with p2:
            chosen_day=st.selectbox("Día típico",["Todos los días"]+DAYS_ES,key="plan_day")
        with p3:
            buffer_pct=st.slider("Margen extra para prepararte",0,50,15,5,format="%d%%",key="prep_buffer")
        prep=hourly_products[hourly_products.mes.isin(selected_months)&hourly_products.sucursal.eq(plan_branch)&hourly_products.canal.isin(selected_channels)].copy()
        if chosen_day!="Todos los días":
            prep=prep[prep.dia_semana.eq(chosen_day)]
        months_start=pd.Period(start_month,freq="M").start_time
        months_end=pd.Period(end_month,freq="M").end_time.normalize()
        calendar=pd.date_range(months_start,months_end,freq="D")
        if chosen_day!="Todos los días":
            target_weekday=DAYS_ES.index(chosen_day)
            calendar=calendar[calendar.dayofweek==target_weekday]
        num_days=len(calendar)
        if prep.empty or num_days==0:
            st.info("Todavía no hay suficientes registros para esa combinación. Prueba otro día, canal o periodo.")
        else:
            by_hour_product=prep.groupby(["hora_num","producto"],as_index=False).unidades.sum()
            by_hour_product["promedio_unidades_dia"]=by_hour_product.unidades/num_days
            hour_totals=by_hour_product.groupby("hora_num").promedio_unidades_dia.sum().sort_values(ascending=False)
            peak_hour=int(hour_totals.index[0])
            st.success(f"Hora de mayor demanda estimada: **{peak_hour:02d}:00** · promedio de {hour_totals.iloc[0]:.1f} unidades por día en esta sucursal.",icon="⏰")
            totals_by_product=by_hour_product.groupby("producto").promedio_unidades_dia.sum().sort_values(ascending=False)
            top_products=totals_by_product.head(6).index.tolist()
            chart_data=by_hour_product.copy()
            chart_data["producto_grafica"]=chart_data.producto.where(chart_data.producto.isin(top_products),"Otros productos")
            chart_data=chart_data.groupby(["hora_num","producto_grafica"],as_index=False).promedio_unidades_dia.sum()
            fig=px.area(chart_data,x="hora_num",y="promedio_unidades_dia",color="producto_grafica",markers=True,title="Unidades promedio estimadas por hora y producto",labels={"hora_num":"Hora del pedido","promedio_unidades_dia":"Unidades / día","producto_grafica":"Producto"},color_discrete_sequence=[ORANGE,RED,"#E8A246","#565A60","#92A06B","#8A5B48","#D9C9B8"])
            fig.update_layout(margin=dict(l=10,r=10,t=52,b=10),legend_title_text="Producto",xaxis=dict(dtick=1,tickformat=".0f",tickvals=sorted(chart_data.hora_num.unique()),ticktext=[f"{int(x):02d}:00" for x in sorted(chart_data.hora_num.unique())]))
            st.plotly_chart(fig,width="stretch")
            hours=sorted(by_hour_product.hora_num.unique().astype(int).tolist())
            hour_options=hours
            chosen_hour=st.selectbox("Elige la hora que vas a preparar",hour_options,index=hour_options.index(peak_hour),format_func=lambda x:f"{x:02d}:00",key="prep_hour")
            at_hour=by_hour_product[by_hour_product.hora_num.eq(chosen_hour)].copy()
            at_hour=at_hour.sort_values("promedio_unidades_dia",ascending=False)
            at_hour["preparacion_sugerida"]=at_hour.promedio_unidades_dia.map(lambda x:math.ceil(x*(1+buffer_pct/100)))
            aa,bb=st.columns(2)
            aa.metric("Hora seleccionada",f"{chosen_hour:02d}:00")
            bb.metric("Unidades promedio",f"{at_hour.promedio_unidades_dia.sum():.1f}",f"Promedio sobre {num_days} día(s)")
            st.caption(f"Preparación sugerida = promedio histórico por producto + {buffer_pct}% de margen. Es una guía simple de capacidad, no un pronóstico automático ni una garantía de venta.")
            display=at_hour[["producto","promedio_unidades_dia","preparacion_sugerida"]].rename(columns={"producto":"Producto","promedio_unidades_dia":"Promedio histórico (unidades/día)","preparacion_sugerida":"Unidades sugeridas"})
            st.dataframe(display.style.format({"Promedio histórico (unidades/día)":"{:.2f}","Unidades sugeridas":"{:.0f}"}),width="stretch",hide_index=True)
            st.download_button("Descargar preparación sugerida (CSV)",display.to_csv(index=False).encode("utf-8-sig"),f"preparacion_{plan_branch.replace(' ','_')}_{chosen_hour:02d}h.csv","text/csv")
            st.caption("La unidad corresponde al SKU registrado; cada combo cuenta como una unidad del producto combo.")

with inventory_tab:
    st.subheader("Existencias al cierre del periodo")
    st.caption("El inventario usa filtros propios de sucursal porque el origen no contiene canal. Para un mes individual, verás el cierre de ese mes; para un rango, el cierre del último mes seleccionado.")
    i1,i2=st.columns([1,2])
    with i1:
        inv_branches=sorted(inventory.sucursal.unique())
        inv_selected_branches=st.multiselect("Sucursal(es) de inventario",inv_branches,default=inv_branches,key="inventory_branches")
    with i2:
        ingredient_options=["Todos los insumos"]+sorted(inventory.insumo_id.unique())
        chosen_ingredient=st.selectbox("Insumo",ingredient_options,key="inventory_ingredient")
    inv_period=inventory[inventory.mes.isin(selected_months)&inventory.sucursal.isin(inv_selected_branches)].copy()
    period_stats=inv_period.copy()
    closing=inv_period[inv_period.mes.eq(end_month)].copy()
    if chosen_ingredient!="Todos los insumos":
        period_stats=period_stats[period_stats.insumo_id.eq(chosen_ingredient)]
        closing=closing[closing.insumo_id.eq(chosen_ingredient)]
    if closing.empty:
        st.info("No hay existencias para esa selección. Marca una sucursal o elige otro insumo.")
    else:
        closing["estado"]=closing.apply(lambda x:"Sin existencia" if x.existencia_final_cierre<=0 else ("Bajo mínimo" if x.existencia_final_cierre<x.nivel_minimo_cierre else "Disponible"),axis=1)
        cut_date=pd.to_datetime(closing.fecha_corte).max().strftime("%d/%m/%Y")
        n_zero=int((closing.existencia_final_cierre<=0).sum())
        n_low=int(((closing.existencia_final_cierre>0)&(closing.existencia_final_cierre<closing.nivel_minimo_cierre)).sum())
        a,b,c,d=st.columns(4)
        a.metric("Renglones de inventario",f"{len(closing):,}",help="Una fila por sucursal e insumo al cierre.")
        b.metric("Disponible",f"{(closing.estado=='Disponible').sum():,}")
        c.metric("Bajo mínimo",f"{n_low:,}")
        d.metric("Sin existencia",f"{n_zero:,}")
        st.caption(f"Existencia al cierre del **{cut_date}**. Las cantidades se muestran por insumo y unidad; no se suman entre unidades diferentes.")
        status_order={"Sin existencia":0,"Bajo mínimo":1,"Disponible":2}
        closing["orden_estado"]=closing.estado.map(status_order)
        closing=closing.sort_values(["orden_estado","sucursal","insumo_id"])
        current_view=closing[["sucursal","insumo_id","unidad","existencia_final_cierre","nivel_minimo_cierre","estado","consumo","merma"]].rename(columns={"sucursal":"Sucursal","insumo_id":"Insumo","unidad":"Unidad","existencia_final_cierre":"Existencia al cierre","nivel_minimo_cierre":"Nivel mínimo","estado":"Estado","consumo":"Consumo del mes","merma":"Merma del mes"})
        st.dataframe(current_view.style.map(lambda v:"color: #b42318; font-weight:700" if v=="Sin existencia" else ("color: #9a6700; font-weight:700" if v=="Bajo mínimo" else ("color: #16794a; font-weight:700" if v=="Disponible" else "")),subset=["Estado"]).format({"Existencia al cierre":"{:,.0f}","Nivel mínimo":"{:,.0f}","Consumo del mes":"{:,.0f}","Merma del mes":"{:,.0f}"}),width="stretch",height=440,hide_index=True)
        l,r=st.columns(2)
        with l:
            low_by_input=period_stats.groupby("insumo_id",as_index=False).dias_bajo_minimo.sum().nlargest(12,"dias_bajo_minimo").sort_values("dias_bajo_minimo")
            fig=px.bar(low_by_input,x="dias_bajo_minimo",y="insumo_id",orientation="h",title="Insumos con más registros bajo mínimo",labels={"insumo_id":"Insumo","dias_bajo_minimo":"Días bajo mínimo"},color_discrete_sequence=[ORANGE])
            fig.update_layout(margin=dict(l=10,r=10,t=52,b=10))
            st.plotly_chart(fig,width="stretch")
        with r:
            by_branch=period_stats.groupby("sucursal",as_index=False).agg(observaciones=("observaciones","sum"),bajo_minimo=("dias_bajo_minimo","sum"))
            by_branch["porcentaje_bajo_minimo"]=by_branch.bajo_minimo/by_branch.observaciones
            fig=px.bar(by_branch.sort_values("porcentaje_bajo_minimo"),x="porcentaje_bajo_minimo",y="sucursal",orientation="h",title="Porcentaje de observaciones bajo mínimo",labels={"sucursal":"Sucursal","porcentaje_bajo_minimo":"Porcentaje"},color_discrete_sequence=[RED])
            fig.update_layout(xaxis_tickformat=".0%",margin=dict(l=10,r=10,t=52,b=10))
            st.plotly_chart(fig,width="stretch")
        st.download_button("Descargar existencias al cierre (CSV)",current_view.to_csv(index=False).encode("utf-8-sig"),"existencias_cierre.csv","text/csv")
    st.info("‘Bajo mínimo’ y ‘sin existencia’ son alertas de revisión; por sí solas no prueban que se hayan perdido ventas.",icon="ℹ️")

with quality_tab:
    st.subheader("Comprobaciones de la base")
    st.dataframe(pd.DataFrame({"Prueba":checks.prueba,"Resultado":checks.resultado,"Estado":checks.correcto.map({True:"Correcto",False:"Revisar"})}),width="stretch",hide_index=True)
    manifest=json.loads((ROOT/"results/generacion.json").read_text())
    st.write(f"Escenario calibrado: {manifest['pedidos']:,} pedidos, {manifest['productos']} SKU, {manifest['sucursales']} sucursales y {manifest['dias']} días.")
    st.caption("La contribución es estimada y no equivale a utilidad neta. El almacenamiento completo y los resúmenes están en Parquet.")

st.divider()
st.caption("Caso académico · datos simulados · MXN · estimaciones históricas sujetas a los supuestos del escenario")

with model_tab:
    st.subheader("Demanda diaria por sucursal y producto")
    st.caption("Elige el municipio, el producto y cuántos días quieres pronosticar. Puedes escribir cualquier número entero de 1 a 30. El pronóstico reúne ambos canales y tiene filtros propios.")
    metric_path=ROOT/"results/modelo.json"
    if not metric_path.exists():
        st.info("Ejecuta python src/entrenar_modelo.py para crear las predicciones.")
    else:
        m=json.loads(metric_path.read_text())
        @st.cache_data
        def load_predictions():
            return pd.read_parquet(DATA/"predicciones_prueba"),pd.read_parquet(DATA/"pronostico_siguiente_dia")
        pred,future=load_predictions()
        catalog=pd.read_parquet(ROOT/"data/raw/catalogo")
        branch_table=pd.read_parquet(ROOT/"data/raw/sucursales")
        names=branch_table.set_index("sucursal_id").nombre.to_dict();pn=catalog.set_index("producto_id").producto.to_dict()
        x,y,z=st.columns([1.3,1.3,1])
        with x:
            sb=st.selectbox("Municipio para predicción",sorted(names),format_func=lambda k:names[k])
        with y:
            sku=st.selectbox("Producto para predicción",sorted(pn),format_func=lambda k:pn[k])
        with z:
            horizon=int(st.number_input("¿Cuántos días quieres pronosticar?",min_value=1,max_value=30,value=7,step=1,key="forecast_horizon"))
        view=pred[pred.sucursal_id.eq(sb)&pred.producto_id.eq(sku)].sort_values("fecha")
        st.divider()
        st.subheader("Pronóstico para varios días")
        multi_path=ROOT/"results/multihorizonte.json"
        if not multi_path.exists():
            st.info("Para habilitar cualquier cantidad de 1 a 30 días, ejecuta: python src/preparar_multihorizonte.py")
            next_view=future[future.sucursal_id.eq(sb)&future.producto_id.eq(sku)]
            if not next_view.empty:
                st.metric(f"Estimación para {m['fecha_pronostico']}",f"{next_view.pronostico_operativo.iloc[0]:.1f}")
        else:
            multi=json.loads(multi_path.read_text())
            @st.cache_data
            def load_multi(signature):
                return (pd.read_parquet(DATA/"pronostico_multihorizonte"),pd.read_parquet(DATA/"metricas_multihorizonte"),pd.read_parquet(DATA/"metricas_por_anticipacion"))
            multi_future,multi_scores,multi_offsets=load_multi((multi_path.stat().st_mtime_ns,multi['huella_modelo']))
            selected_future=multi_future[multi_future.sucursal_id.eq(sb)&multi_future.producto_id.eq(sku)&multi_future.horizonte_dias.le(horizon)].copy().sort_values("fecha")
            operational_col="prediction" if multi['modelo_operativo']=="Random Forest" else "baseline_semanal"
            selected_future['pronostico_operativo']=selected_future[operational_col]
            if selected_future.empty:
                st.warning("No hay pronósticos para la selección. Vuelve a preparar los horizontes.")
            else:
                first_date=pd.to_datetime(selected_future.fecha).min().strftime("%d/%m/%Y")
                final_date=pd.to_datetime(selected_future.fecha).max().strftime("%d/%m/%Y")
                st.caption(f"Historial conocido hasta {multi['fecha_ultimo_observado']}. Periodo pronosticado: {first_date} a {final_date}. Ambos canales juntos. Modelo operativo: {multi['modelo_operativo']}.")
                a,b,c=st.columns(3)
                a.metric("Unidades esperadas en el periodo",f"{selected_future.pronostico_operativo.sum():,.1f}")
                b.metric("Promedio diario estimado",f"{selected_future.pronostico_operativo.mean():,.1f}")
                peak=selected_future.loc[selected_future.pronostico_operativo.idxmax()]
                c.metric("Día con mayor demanda estimada",pd.to_datetime(peak.fecha).strftime("%d/%m"),f"{peak.pronostico_operativo:,.1f} unidades",delta_color="off")
                graph=selected_future.melt(id_vars=['fecha'],value_vars=['prediction','baseline_semanal'],var_name='Modelo',value_name='Unidades estimadas')
                graph['Modelo']=graph.Modelo.map({'prediction':'Random Forest recursivo','baseline_semanal':'Repetición de última semana conocida'})
                fig=px.line(graph,x='fecha',y='Unidades estimadas',color='Modelo',markers=True,title=f"Pronóstico de {horizon} día(s): {pn[sku]} en {names[sb]}",color_discrete_sequence=[ORANGE,'#6B7280'])
                st.plotly_chart(fig,width="stretch")
                display=selected_future[['fecha','horizonte_dias','prediction','baseline_semanal','pronostico_operativo']].copy()
                display['fecha']=pd.to_datetime(display.fecha).dt.strftime('%Y-%m-%d')
                display=display.rename(columns={'fecha':'Fecha','horizonte_dias':'Día de anticipación','prediction':'Random Forest','baseline_semanal':'Baseline semanal','pronostico_operativo':'Estimación operativa'})
                st.dataframe(display.style.format({'Random Forest':'{:,.2f}','Baseline semanal':'{:,.2f}','Estimación operativa':'{:,.2f}'}),hide_index=True,width="stretch")
                st.download_button("Descargar pronóstico del periodo (CSV)",display.to_csv(index=False).encode('utf-8-sig'),f"pronostico_{sb}_{sku}_{horizon}_dias.csv","text/csv",key='download_multi')
                st.caption("Los valores decimales son demanda esperada. 30 días significa 30 días consecutivos; no necesariamente un mes calendario. Las fechas pertenecen al escenario simulado y no a la fecha actual.")
            st.markdown(f"#### Evaluación histórica de ventanas de {horizon} día(s)")
            evaluation=multi_scores[multi_scores.horizonte_dias.eq(horizon)].copy()
            evaluation=evaluation[['modelo','MAE_diario','RMSE_diario','MAE_total_periodo','RMSE_total_periodo','observaciones_diarias','ventanas_serie']].rename(columns={'modelo':'Modelo','MAE_diario':'MAE diario','RMSE_diario':'RMSE diario','MAE_total_periodo':'MAE del total del periodo','RMSE_total_periodo':'RMSE del total del periodo','observaciones_diarias':'Predicciones diarias','ventanas_serie':'Ventanas por serie'})
            st.dataframe(evaluation.style.format({'MAE diario':'{:.4f}','RMSE diario':'{:.4f}','MAE del total del periodo':'{:.4f}','RMSE del total del periodo':'{:.4f}'}),hide_index=True,width='stretch')
            st.caption(f"Métricas globales de las {multi['n_series']} series y {multi['n_origenes']} fechas de origen; no cambian con los filtros de sucursal y producto. El error diario usa todos los días del periodo y el error del total compara las sumas de cada periodo. Las ventanas se solapan y no son independientes.")
            with st.expander("Cómo se evalúan varios días y cómo cambia el error"):
                st.write("Cada ventana se emite usando sólo los datos conocidos hasta su origen. Para el segundo día y siguientes se reutilizan predicciones, sin introducir las ventas futuras observadas. El baseline repite la última semana conocida. Se conserva el modelo seleccionado en la validación original de un día; esta prueba no se usa para elegir hiperparámetros.")
                st.write("Orígenes de prueba: "+", ".join(multi['origenes_prueba']))
                offset_view=multi_offsets[multi_offsets.dia_anticipacion.le(horizon)]
                st.plotly_chart(px.line(offset_view,x='dia_anticipacion',y='RMSE',color='modelo',markers=True,labels={'dia_anticipacion':'Días de anticipación','RMSE':'RMSE (unidades)','modelo':'Modelo'},title='Error del día exacto según anticipación'),width='stretch')
                st.write("Datos simulados. No se presentan intervalos de confianza y el error puede aumentar a mayor plazo. La promoción futura usa el calendario programado del simulador, supuesto conocido al emitir el pronóstico.")
        with st.expander("Evaluación histórica original de un día"):
            st.write(f"Prueba: {m['prueba'][0]} a {m['prueba'][1]}. Modelo elegido con validación: **{m['modelo_operativo_elegido_en_validacion']}**.")
            rows=[{"Modelo":"Random Forest",**m["prueba_random_forest"]},{"Modelo":"Mismo día de la semana anterior",**m["prueba_baseline_semanal"]}]
            st.dataframe(pd.DataFrame(rows).rename(columns={"n":"Observaciones"}),hide_index=True)
            st.caption("MAE y RMSE se expresan en unidades por día, sucursal y SKU. Un valor menor indica menor error. Son resultados sobre datos simulados.")
            chart=view.melt(id_vars=["fecha"],value_vars=["unidades","prediction","baseline_semanal"],var_name="Serie",value_name="Unidades")
            chart["Serie"]=chart.Serie.map({"unidades":"Observado","prediction":"Random Forest","baseline_semanal":"Baseline semanal"})
            st.plotly_chart(px.line(chart,x="fecha",y="Unidades",color="Serie",title="Demanda observada y predicciones en prueba"),width="stretch")
            st.download_button("Descargar evaluación histórica de un día",view.to_csv(index=False).encode("utf-8-sig"),"evaluacion_un_dia.csv","text/csv")
        with st.expander("Variables y evaluación del modelo"):
            st.write("Se compararon dos profundidades de Random Forest en julio-agosto de 2026. El conjunto de septiembre-octubre se reservó para la prueba final. El baseline usa las unidades observadas siete días antes.")
            importance=pd.DataFrame(list(m["importancia_variables"].items()),columns=["Variable","Importancia"]).sort_values("Importancia",ascending=False)
            st.dataframe(importance,hide_index=True)
