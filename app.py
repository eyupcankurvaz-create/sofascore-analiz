
st.markdown("""
<style>

/* Genel yazılar */
.stApp,
.stApp p,
.stApp label,
.stApp span,
.stApp div,
.stMarkdown,
.stMarkdown p,
.stMarkdown li {
    color: #F1F5F9;
}

/* Arka plan */
.stApp {
    background: #101827;
}

/* Başlıklar */
h1, h2, h3, h4 {
    color: #55D6E8 !important;
    font-weight: 800 !important;
}

/* Sol menü */
[data-testid="stSidebar"] {
    background: #0B1220;
}

[data-testid="stSidebar"] * {
    color: #F1F5F9 !important;
}

/* Bilgi kutuları */
[data-testid="stAlert"] {
    background: #1B2940;
    border: 1px solid #405778;
}

[data-testid="stAlert"] p {
    color: #FFFFFF !important;
}

/* Metrik kartları */
div[data-testid="stMetric"] {
    background: #1B2940;
    border: 1px solid #405778;
    border-radius: 12px;
    padding: 14px;
}

div[data-testid="stMetricLabel"] * {
    color: #B9C9DF !important;
}

div[data-testid="stMetricValue"] * {
    color: #FFFFFF !important;
    font-weight: 800 !important;
}

div[data-testid="stMetricDelta"] * {
    color: #55D6E8 !important;
}

/* Kartlar */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #172338;
    border: 1px solid #405778;
    border-radius: 12px;
}

/* Seçim kutusu */
div[data-baseweb="select"] * {
    color: #FFFFFF !important;
    background-color: #1B2940 !important;
}

/* Açıklamalar */
.stCaption,
[data-testid="stCaptionContainer"] * {
    color: #B9C9DF !important;
}

/* Butonlar */
.stButton button {
    background: #203653;
    color: #FFFFFF !important;
    border: 1px solid #55D6E8;
    border-radius: 9px;
    font-weight: 700;
}

.stButton button:hover {
    background: #29496B;
    color: #FFFFFF !important;
}

/* İlerleme çubukları */
.stProgress > div > div > div {
    background: #36C6D7;
}

/* Ayırıcı */
hr {
    border-color: #405778;
}

</style>
""", unsafe_allow_html=True)
