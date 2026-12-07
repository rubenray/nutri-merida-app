import streamlit as st
from nutri_backend import (
    calcular_metricas,
    obtener_frutas_yucatan,
    generar_menu_gemini,
    generar_codigo_latex,
    generar_pdf_bytes
)

st.set_page_config(page_title="NutriPlan Mérida AI", page_icon="🥑", layout="wide")

api_key = st.secrets.get("GEMINI_API_KEY", None)
if not api_key:
    api_key = st.sidebar.text_input("Ingresa tu Gemini API Key:", type="password")

st.title("🥑 NutriPlan Mérida AI")

with st.expander("📝 Ingresar datos personales y peso", expanded=True):
    with st.form("form_datos_movil"):
        nombre = st.text_input("Nombre completo:", placeholder="Ej. Carlos Pérez")
        
        col_a, col_b = st.columns(2)
        with col_a:
            peso = st.number_input("Peso actual (kg)", min_value=40.0, max_value=200.0, value=82.0, step=0.1, format="%.1f")
            altura = st.number_input("Altura (cm)", min_value=130.0, max_value=220.0, value=172.0, step=1.0)
            edad = st.number_input("Edad (años)", min_value=18, max_value=90, value=45, step=1)
            sexo = st.selectbox("Sexo biológico", ["Hombre", "Mujer"])
        with col_b:
            cintura = st.number_input("Cintura (cm)", min_value=50.0, max_value=180.0, value=94.0, step=0.5)
            cuello = st.number_input("Cuello (cm)", min_value=25.0, max_value=60.0, value=39.0, step=0.5)
            complexion = st.selectbox("Complexión", ["Delgado", "Medio", "Robusto"])
            actividad = st.selectbox("Actividad física", ["Sedentario", "Ligero", "Moderado", "Intenso"])

        cadera = 0.0
        if sexo == "Mujer":
            cadera = st.number_input("Cadera (cm)", min_value=60.0, max_value=180.0, value=102.0, step=0.5)

        meta_kg = st.slider("Kilos a bajar (máx. 10 kg)", min_value=1.0, max_value=10.0, value=8.0, step=0.5)
        preferencias = st.text_input("Alergias o preferencias:", placeholder="Ej. sin lácteos, sin cerdo")

        generar_btn = st.form_submit_button("Calcular y Generar Plan con IA", type="primary", use_container_width=True)

nombre_mostrar = nombre.strip() if nombre.strip() else "Paciente"

datos_usuario = {
    "nombre": nombre_mostrar,
    "sexo": sexo, "edad": edad, "peso": peso, "altura": altura,
    "complexion": complexion, "actividad": actividad, "meta_kg": meta_kg
}
metricas = calcular_metricas(sexo, edad, peso, altura, complexion, actividad, cintura, cuello, cadera, meta_kg)
frutas_mes = obtener_frutas_yucatan()

st.subheader(f"📊 Evaluación de {nombre_mostrar}")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Grasa Corporal", f"{metricas['grasa_pct']}%", f"IMC: {metricas['imc']}")
col2.metric("Meta Calórica", f"{metricas['calorias']} kcal", f"Gasto: {metricas['get']} kcal")
col3.metric("Tiempo Estimado", f"{metricas['semanas']} semanas", f"~{metricas['meses']} meses")
col4.metric("Macros Diarios", f"{metricas['macros']['proteina_g']}g Prot", f"{metricas['macros']['carbs_g']}g C | {metricas['macros']['grasas_g']}g G")

st.info(f"**Frutas de temporada sugeridas en Mérida:** {', '.join(frutas_mes)}")

if generar_btn:
    if not api_key:
        st.error("Configura tu `GEMINI_API_KEY` en Streamlit Secrets o ingrésala en el menú superior izquierdo.")
    else:
        with st.spinner(f"Diseñando el menú semanal yucateco para {nombre_mostrar}..."):
            try:
                menu_generado = generar_menu_gemini(api_key, datos_usuario, metricas, frutas_mes, preferencias)
                st.session_state["menu_generado"] = menu_generado
                st.session_state["nombre_guardado"] = nombre_mostrar
            except Exception as e:
                st.error(f"Error al conectar con la API de Gemini: {e}")

if "menu_generado" in st.session_state:
    menu_actual = st.session_state["menu_generado"]
    nombre_archivo = st.session_state.get("nombre_guardado", "Paciente").replace(" ", "_")

    st.subheader(f"📥 Descargar Plan de {st.session_state.get('nombre_guardado', 'Paciente')}")
    c_pdf, c_tex = st.columns(2)
    
    pdf_bytes = generar_pdf_bytes(datos_usuario, metricas, frutas_mes, menu_actual)
    c_pdf.download_button(
        label="📄 Descargar PDF",
        data=pdf_bytes,
        file_name=f"Plan_Nutricional_{nombre_archivo}.pdf",
        mime="application/pdf",
        use_container_width=True
    )

    latex_str = generar_codigo_latex(datos_usuario, metricas, frutas_mes, menu_actual)
    c_tex.download_button(
        label="📝 Descargar LaTeX (.tex)",
        data=latex_str,
        file_name=f"Plan_Nutricional_{nombre_archivo}.tex",
        mime="text/plain",
        use_container_width=True
    )

    st.divider()
    st.markdown(menu_actual)

