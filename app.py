import streamlit as st
import pandas as pd
import re
import unicodedata

# ---------- Helpers de normalización ----------
def strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", str(s))
        if unicodedata.category(c) != "Mn"
    )

def norm(s) -> str:
    return strip_accents(str(s)).lower().strip()

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    mapping = {c: c.strip().upper() for c in df.columns}
    df = df.rename(columns=mapping)
    if "CÓDIGO" in df.columns and "CODIGO" not in df.columns:
        df = df.rename(columns={"CÓDIGO": "CODIGO"})
    if "DESCRIPCIÓN" in df.columns and "DESCRIPCION" not in df.columns:
        df = df.rename(columns={"DESCRIPCIÓN": "DESCRIPCION"})
    return df

@st.cache_data
def load_data():
    xls = pd.ExcelFile("matriculas.xlsx")
    return {
        "SUCURSALES": normalize_columns(xls.parse("SUCURSALES")),
        "COMPRAS":    normalize_columns(xls.parse("COMPRAS")),
        "AGENCIAS":   normalize_columns(xls.parse("AGENCIAS")),
        "MOVILIDADES":normalize_columns(xls.parse("MOVILIDADES")),
    }

# ---------- Resaltado ignorando tildes ----------
def highlight(text: str, q: str) -> str:
    if not q:
        return str(text)
    original = str(text)
    norm_chars = []
    index_map = []
    for i, ch in enumerate(original):
        decomp = unicodedata.normalize("NFD", ch)
        for d in decomp:
            if unicodedata.category(d) != "Mn":
                norm_chars.append(d)
                index_map.append(i)
    norm_text = "".join(norm_chars).lower()
    norm_q = norm(q)
    if not norm_q:
        return original
    pattern = re.compile(re.escape(norm_q), re.IGNORECASE)
    result = []
    last_orig = 0
    for m in pattern.finditer(norm_text):
        start_norm, end_norm = m.start(), m.end()
        start_orig = index_map[start_norm]
        end_orig = index_map[end_norm - 1] + 1
        result.append(original[last_orig:start_orig])
        result.append(
            f"<mark style='background:#ffd700;color:#1f4e79;font-weight:700;padding:0 2px;border-radius:3px'>"
            f"{original[start_orig:end_orig]}"
            f"</mark>"
        )
        last_orig = end_orig
    result.append(original[last_orig:])
    return "".join(result)

# ---------- Palabras clave -> código ----------
keyword_map = {
    # 207
    "aceite wd40": "207","aceite lubricante":"207","agua destilada":"207","anti óxido":"207","arandelas":"207",
    "arena":"207","bornera":"207","brocas para taladro":"207","bulones":"207","cable":"207","cabo trenzado":"207",
    "candado":"207","caño pvc":"207","caño galvanizado":"207","cemento":"207","cinta aisladora":"207",
    "cinta autosoldable":"207","cinta enmascarar":"207","conector abulonado":"207","cruceta":"207","disyuntor":"207",
    "electrodo":"207","esmalte sintético":"207","espuma de poliuretano":"207","fotocontrol":"207","fusible":"207",
    "grampas":"207","grasa conductora":"207","hierros varios":"207","hilo al recocido":"207","ladrillo":"207",
    "linterna":"207","llave térmica":"207","loseta de hormigón":"207","manguera":"207",
    "materiales de pinturería":"207","materiales varios de ferretería":"207","malla de hierro":"207","morceto":"207",
    "mosquetón":"207","panel led para sub-estación":"207","perfil normal":"207","perfiles de hierro":"207","piedra":"207",
    "pilas":"207","placa alto impacto":"207","placas compensadas de madera":"207","planchuela de hierro":"207",
    "precintos":"207","silicona":"207","soga":"207","soporte reconectador":"207","terminal pre-aislado":"207",
    "termocontraible":"207","trapos de algodón":"207","tuerca exagonal":"207","varilla roscada":"207",
    "zapatilla prolongador":"207",
    # 227
    "arco sierra":"227","caja de herramientas":"227","cepillo de acero":"227","cincha con criquet":"227",
    "cortacables":"227","cortafierro":"227","cutter":"227","disco de corte":"227","eslinga":"227","espátula":"227",
    "hacha":"227","lima":"227","llave allen":"227","llave t":"227","llave combinada":"227","mechas":"227","pala":"227",
    "pinza":"227","pulsiana":"227","sierra copa":"227","soldador tubular":"227","soplete soldador":"227",
    # 200
    "calculadora":"200","cortina":"200","escritorio":"200","estufa":"200","heladera":"200","pava electrica":"200",
    "pizarra":"200","silla":"200","ventilador":"200",
    # 202
    "alicate corta perno":"202","amoladora angular":"202","binoculares":"202","bomba centrífuga":"202",
    "bomba estercolera":"202","cajón porta herramienta":"202","electrobomba":"202","generador":"202","hormigonera":"202",
    "llave de impacto":"202","manómetro":"202","motosierra":"202","pinza hidráulica prensa terminales":"202",
    "pistola para pintar":"202","podadora de altura":"202","relaciómetro":"202","rotomartillo":"202","sierra sable":"202",
    "sunchadora":"202","taladro":"202","taladro hoyador":"202",
}

# ---------- Estilos globales ----------
st.markdown("""
<style>
    .stApp { background-color: #f0f4f8; }

    .app-header {
        background: linear-gradient(135deg, #1f4e79 0%, #2e6da4 100%);
        color: white;
        padding: 28px 32px;
        border-radius: 16px;
        margin-bottom: 28px;
        box-shadow: 0 4px 16px rgba(31,78,121,0.25);
    }
    .app-header h1 { margin: 0; font-size: 1.9rem; font-weight: 700; letter-spacing: -0.5px; }
    .app-header p { margin: 6px 0 0; font-size: 0.95rem; opacity: 0.85; }

    .stSelectbox label { font-weight: 600; color: #1f4e79; }
    .stTextInput label { font-weight: 600; color: #1f4e79; }

    .card-keyword {
        background: #1f4e79;
        border-left: 5px solid #ffd700;
        border-radius: 12px;
        padding: 16px 20px;
        margin: 10px 0;
        box-shadow: 0 2px 8px rgba(31,78,121,0.18);
    }
    .card-keyword h4 { color: #ffd700; margin: 0 0 8px; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.5px; }
    .card-keyword .code-badge { display: inline-block; background: rgba(255,255,255,0.15); color: #fff; font-weight: 700; font-size: 1.1rem; padding: 2px 10px; border-radius: 6px; margin-right: 8px; }
    .card-keyword .desc { color: #e8f0fe; font-size: 1rem; display: inline; }

    .card-result {
        background: #ffffff;
        border: 1px solid #d0dce8;
        border-left: 5px solid #1f4e79;
        border-radius: 12px;
        padding: 16px 20px;
        margin: 10px 0;
        box-shadow: 0 1px 4px rgba(31,78,121,0.08);
    }
    .card-result h4 { color: #1f4e79; margin: 0 0 6px; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.5px; }
    .card-result .code-badge { display: inline-block; background: #1f4e79; color: #fff; font-weight: 700; font-size: 1.1rem; padding: 2px 10px; border-radius: 6px; margin-right: 8px; }
    .card-result .desc { color: #2c3e50; font-size: 1rem; display: inline; }

    hr { border: none; border-top: 1px solid #d0dce8; margin: 18px 0; }
</style>
""", unsafe_allow_html=True)

# ---------- Header ----------
st.markdown("""
<div class="app-header">
    <h1>🔎 Buscador de Códigos</h1>
    <p>Buscá códigos por número, descripción o palabra clave</p>
</div>
""", unsafe_allow_html=True)

data = load_data()

# ---------- Selectores ----------
col1, col2 = st.columns([1, 2])
with col1:
    categoria = st.selectbox("Categoría:", ["SUCURSALES", "AGENCIAS", "COMPRAS", "MOVILIDADES"])
with col2:
    q = st.text_input("Número o descripción:", placeholder="Ej: taladro, 202, cable...")

df = data[categoria]

# ---------- Resultados ----------
if q:
    qn = norm(q)

    # 1) Coincidencias por palabras clave
    matches = [(phrase, code) for phrase, code in keyword_map.items() if qn in norm(phrase)]

    if matches:
        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown("<p style='color:#1f4e79;font-weight:600;font-size:0.9rem;margin-bottom:4px'>🔑 COINCIDENCIAS POR PALABRA CLAVE</p>", unsafe_allow_html=True)
        for phrase, code in matches:
            rows = df[df["CODIGO"].astype(str) == str(code)]
            if not rows.empty:
                desc = rows.iloc[0]["DESCRIPCION"]
                st.markdown(
                    f"""<div class="card-keyword">
                      <h4>🔑 Palabra clave: {highlight(phrase, q)}</h4>
                      <span class="code-badge">{code}</span>
                      <span class="desc">{highlight(desc, q)}</span>
                    </div>""",
                    unsafe_allow_html=True
                )
            else:
                st.warning(f"La palabra clave '{phrase}' apunta al código {code}, pero no existe en **{categoria}**.")

    # 2) Búsqueda normal en código/descr.
    mask = df.apply(
        lambda r: qn in norm(r.get("CODIGO","")) or qn in norm(r.get("DESCRIPCION","")),
        axis=1
    )
    results = df[mask]

    if not results.empty:
        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown(f"<p style='color:#1f4e79;font-weight:600;font-size:0.9rem;margin-bottom:4px'>📋 RESULTADOS EN {categoria}</p>", unsafe_allow_html=True)
        for _, r in results.iterrows():
            st.markdown(
                f"""<div class="card-result">
                  <h4>📌 Código</h4>
                  <span class="code-badge">{r['CODIGO']}</span>
                  <span class="desc">{highlight(r['DESCRIPCION'], q)}</span>
                </div>""",
                unsafe_allow_html=True
            )
    elif not matches:
        st.warning("⚠️ No se encontraron resultados.")
