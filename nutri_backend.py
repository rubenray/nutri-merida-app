import datetime
import math
from google import genai
from fpdf import FPDF

def calcular_metricas(sexo, edad, peso, altura_cm, complexion, actividad, cintura, cuello, cadera, meta_kg):
    altura_m = altura_cm / 100
    imc = peso / (altura_m ** 2)

    try:
        if sexo == "Hombre":
            grasa_marina = 495 / (1.0324 - 0.19077 * math.log10(cintura - cuello) + 0.15456 * math.log10(altura_cm)) - 450
        else:
            grasa_marina = 495 / (1.29579 - 0.35004 * math.log10(cintura + cadera - cuello) + 0.22100 * math.log10(altura_cm)) - 450
        grasa_marina = max(3.0, min(60.0, round(grasa_marina, 1)))
    except ValueError:
        sexo_val = 1 if sexo == "Hombre" else 0
        ajuste = {"Delgado": 1.5, "Medio": 0.0, "Robusto": -2.0}[complexion]
        grasa_marina = round((1.20 * imc) + (0.23 * edad) - (10.8 * sexo_val) - 5.4 + ajuste, 1)

    if sexo == "Hombre":
        tmb = (10 * peso) + (6.25 * altura_cm) - (5 * edad) + 5
    else:
        tmb = (10 * peso) + (6.25 * altura_cm) - (5 * edad) - 161

    factores = {"Sedentario": 1.2, "Ligero": 1.375, "Moderado": 1.55, "Intenso": 1.725}
    get = tmb * factores[actividad]

    piso_calorico = 1500 if sexo == "Hombre" else 1200
    calorias_obj = max(piso_calorico, round(get - 550))
    semanas = round(meta_kg / 0.6)

    macros = {
        "proteina_g": round((calorias_obj * 0.30) / 4),
        "carbs_g": round((calorias_obj * 0.40) / 4),
        "grasas_g": round((calorias_obj * 0.30) / 9),
    }

    return {
        "imc": round(imc, 1),
        "grasa_pct": grasa_marina,
        "get": round(get),
        "calorias": calorias_obj,
        "semanas": semanas,
        "meses": round(semanas / 4.3, 1),
        "macros": macros,
    }

def obtener_frutas_yucatan():
    mes = datetime.datetime.now().month
    catalogo = {
        12: ["Mandarina", "Naranja dulce", "Guayaba", "Papaya maradol", "Piña", "Toronja", "Jícama"],
        1:  ["Naranja dulce", "Mandarina", "Toronja", "Papaya", "Piña", "Guayaba"],
        2:  ["Papaya", "Sandía", "Melón", "Piña", "Naranja", "Fresa"],
        3:  ["Sandía", "Melón", "Papaya", "Mango ataulfo", "Piña", "Mamey"],
        4:  ["Ciruela yucateca", "Mango", "Sandía", "Melón", "Mamey", "Papaya"],
        5:  ["Mango", "Ciruela", "Sandía", "Papaya", "Piña", "Melón"],
        6:  ["Mango", "Pitahaya", "Aguacate local", "Papaya", "Piña", "Sandía"],
        7:  ["Pitahaya", "Huaya", "Mango", "Aguacate", "Papaya", "Sandía"],
        8:  ["Pitahaya", "Huaya", "Nance", "Guayaba", "Papaya", "Limón"],
        9:  ["Guayaba", "Papaya", "Naranja", "Toronja", "Plátano", "Melón"],
        10: ["Mandarina", "Naranja", "Toronja", "Guayaba", "Papaya", "Chicozapote"],
        11: ["Mandarina", "Naranja", "Guayaba", "Jícama", "Papaya", "Toronja"]
    }
    return catalogo.get(mes, ["Papaya maradol", "Naranja dulce", "Piña", "Guayaba"])

def generar_menu_gemini(api_key, datos_usuario, metricas, frutas, preferencias):
    client = genai.Client(api_key=api_key)
    nombre_paciente = datos_usuario["nombre"]
    pref_txt = preferencias if preferencias else "Ninguna"
    prompt = (
        f"Actúa como un nutriólogo clínico experto en gastronomía de Mérida, Yucatán, México. "
        f"Diseña un plan de alimentación semanal (Lunes a Domingo) personalizado para {nombre_paciente} con recetas prácticas y porciones exactas en gramos/tazas.\n\n"
        f"DATOS DEL PACIENTE:\n"
        f"- Nombre: {nombre_paciente}\n"
        f"- Sexo: {datos_usuario['sexo']}, Edad: {datos_usuario['edad']} años\n"
        f"- Peso actual: {datos_usuario['peso']} kg | Altura: {datos_usuario['altura']} cm | Complexión: {datos_usuario['complexion']}\n"
        f"- Porcentaje de grasa corporal (Método Marina EE. UU.): {metricas['grasa_pct']}%\n"
        f"- Meta: Bajar {datos_usuario['meta_kg']} kg en aproximadamente {metricas['semanas']} semanas ({metricas['meses']} meses)\n"
        f"- Requerimiento calórico diario objetivo: {metricas['calorias']} kcal/día\n"
        f"- Macronutrientes diarios: {metricas['macros']['proteina_g']}g Proteína, {metricas['macros']['carbs_g']}g Carbohidratos, {metricas['macros']['grasas_g']}g Grasas\n"
        f"- Restricciones o preferencias adicionales: {pref_txt}\n\n"
        f"REGLAS OBLIGATORIAS:\n"
        f"1. Dirígete a {nombre_paciente} de manera cordial al inicio del plan.\n"
        f"2. Usa ingredientes locales accesibles en mercados de Mérida (Mercado Lucas de Gálvez, súper locales): hoja de chaya (siempre indicar hervirla 10 min), frijol kabax (sin manteca), naranja agria, cebolla morada, pepita de calabaza, queso panela, pechuga de pollo, pescado (mero, robalo, boquinete), lomo de cerdo magro para poc chuc asado, calabacita local, chayote, rábano, tortilla de maíz.\n"
        f"3. Prioriza estas frutas de temporada actuales en Yucatán: {', '.join(frutas)}.\n"
        f"4. Estructura cada día (Lunes a Domingo) en: Desayuno, Colación Matutina, Comida, Colación Vespertina y Cena.\n"
        f"5. Incluye al final 'Recetas Clave Yucatán Ligero' (3 recetas rápidas paso a paso) y una 'Lista de Compras Semanal'.\n"
        f"6. Usa texto limpio en formato Markdown sin emojis complejos para facilitar la exportación a PDF y LaTeX."
    )
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt,
    )
    return response.text

def generar_codigo_latex(datos_usuario, metricas, frutas, contenido_menu):
    nombre_limpio = datos_usuario['nombre'].replace("&", "\\&").replace("%", "\\%").replace("_", "\\_")
    lineas = [
        r"\documentclass[11pt,a4paper]{article}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[spanish]{babel}",
        r"\usepackage{geometry}",
        r"\usepackage{booktabs}",
        r"\geometry{margin=2cm}",
        r"\title{\textbf{Plan Nutricional Personalizado -- Mérida, Yucatán}}",
        rf"\author{{Paciente: {nombre_limpio}}}",
        r"\date{\today}",
        r"\begin{document}",
        r"\maketitle",
        rf"\section*{{Evaluación Antropométrica de {nombre_limpio}}}",
        r"\begin{tabular}{ll}",
        r"\toprule",
        r"\textbf{Parámetro} & \textbf{Valor} \\",
        r"\midrule",
        rf"Paciente & {nombre_limpio} \\",
        rf"Peso / Altura & {datos_usuario['peso']} kg / {datos_usuario['altura']} cm \\",
        rf"Complexión & {datos_usuario['complexion']} \\",
        rf"IMC & {metricas['imc']} kg/m$^2$ \\",
        rf"Grasa Corporal (Marina EE. UU.) & {metricas['grasa_pct']}\% \\",
        rf"Meta de Reducción & {datos_usuario['meta_kg']} kg en {metricas['semanas']} semanas ({metricas['meses']} meses) \\",
        rf"Calorías Objetivo & {metricas['calorias']} kcal/día \\",
        rf"Macronutrientes & {metricas['macros']['proteina_g']}g Prot | {metricas['macros']['carbs_g']}g Carb | {metricas['macros']['grasas_g']}g Grasas \\",
        rf"Frutas de Temporada & {', '.join(frutas)} \\",
        r"\bottomrule",
        r"\end{tabular}",
        r"\section*{Menú Semanal y Recetario}",
        r"\begin{verbatim}",
        contenido_menu,
        r"\end{verbatim}",
        r"\end{document}"
    ]
    return "\n".join(lineas)

def generar_pdf_bytes(datos_usuario, metricas, frutas, contenido_menu):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    pdf.set_font("Helvetica", "B", 15)
    titulo = f"Plan Nutricional Personalizado - {datos_usuario['nombre']}"
    pdf.cell(0, 10, titulo.encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "I", 10)
    pdf.cell(0, 6, "Merida, Yucatan | Disenado con NutriPlan AI", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, "Diagnostico Antropometrico y Metas:", ln=True)
    pdf.set_font("Helvetica", "", 10)
    resumen = (
        f"Paciente: {datos_usuario['nombre']}\n"
        f"Peso: {datos_usuario['peso']} kg | Altura: {datos_usuario['altura']} cm | Complexion: {datos_usuario['complexion']}\n"
        f"IMC: {metricas['imc']} kg/m2 | Grasa Corporal (Marina EE. UU.): {metricas['grasa_pct']}%\n"
        f"Meta: -{datos_usuario['meta_kg']} kg en {metricas['semanas']} semanas (~{metricas['meses']} meses)\n"
        f"Calorias Diarias: {metricas['calorias']} kcal | Macros: {metricas['macros']['proteina_g']}g P / {metricas['macros']['carbs_g']}g C / {metricas['macros']['grasas_g']}g G\n"
        f"Frutas de Temporada: {', '.join(frutas)}"
    )
    pdf.multi_cell(0, 6, resumen.encode("latin-1", "replace").decode("latin-1"))
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, "Menu Semanal y Recetas:", ln=True)
    pdf.set_font("Helvetica", "", 9.5)
    texto_limpio = contenido_menu.replace("**", "").replace("### ", "").replace("## ", "")
    pdf.multi_cell(0, 5.5, texto_limpio.encode("latin-1", "replace").decode("latin-1"))

    return bytes(pdf.output())

