
import streamlit as st
import requests
import time
from datetime import datetime

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(ellipse at 10% 0%, #243f72 0%, transparent 35%),
        radial-gradient(ellipse at 90% 10%, #35265f 0%, transparent 32%),
        linear-gradient(135deg, #101b32, #14243d 55%, #101c32);
    color: #f8fbff;
}

.block-container {
    max-width: 1700px;
    padding: 1.5rem 2rem 2rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

h1, h2, h3, p, label {
    color: #f8fbff !important;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#172b4b,#19243d);
    border-right: 1px solid #46618b;
}

.hero {
    background: linear-gradient(115deg,#24518a,#343c79 55%,#245b69);
    border: 1px solid #668bc4;
    border-radius: 24px;
    padding: 34px;
    text-align: center;
    box-shadow: 0 15px 45px #0005;
    margin-bottom: 24px;
}

.league {
    color: #c6ddff;
    font-size: 14px;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.teams {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 25px;
    flex-wrap: wrap;
    margin: 22px 0;
}

.team {
    font-size: clamp(18px,2.3vw,30px);
    font-weight: 800;
    max-width: 38%;
    color: white;
}

.score {
    font-size: clamp(40px,5vw,64px);
    font-weight: 900;
    letter-spacing: 4px;
    color: #ffffff;
    text-shadow: 0 4px 20px #8ac5ff66;
}

.live {
    display: inline-block;
    color: #ffffff;
    background: linear-gradient(90deg,#079b70,#18c995);
    border: 1px solid #75f3ca;
    border-radius: 30px;
    padding: 9px 20px;
    font-weight: 800;
    box-shadow: 0 0 20px #16d99a55;
}

.panel {
    background: linear-gradient(145deg,#203b60,#1b2d4c);
    border: 1px solid #496b9a;
    border-radius: 19px;
    padding: 23px;
    min-height: 155px;
    box-shadow: 0 10px 28px #0003;
    margin-bottom: 15px;
    transition: .2s ease;
}

.panel:hover {
    border-color: #85b8ff;
    box-shadow: 0 12px 30px #428bff33;
    transform: translateY(-2px);
}

.panel-title {
    color: #a9caff;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}

.panel-value {
    font-size: clamp(18px,2vw,25px);
    font-weight: 850;
    margin-top: 19px;
    color: #ffffff;
}

.panel-sub {
    color: #b3c5df;
    font-size: 12px;
    margin-top: 10px;
}

.section-title {
    font-size: 21px;
    font-weight: 850;
    margin: 28px 0 16px;
    color: #d5e6ff;
}

.brand {
    font-size: 29px;
    font-weight: 950;
    letter-spacing: 1.5px;
    color: white;
}

.brand span {
    background: linear-gradient(90deg,#4ce6b0,#55b8ff,#bd91ff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.sidebar-note {
    background: linear-gradient(120deg,#243e63,#263455);
    border: 1px solid #49658d;
    border-radius: 14px;
    padding: 15px;
    color: #d0e0f7;
    font-size: 13px;
}

.footer {
    color: #a9bfdc;
    font-size: 12px;
    text-align: center;
    padding: 20px;
    border-top: 1px solid #354c6d;
    margin-top: 20px;
}

div[data-testid="stSelectbox"] label {
    color: #c8dcf7 !important;
    font-weight: 700;
}

div[data-testid="stSelectbox"] > div > div {
    background: #263d60;
    border-color: #6384b0;
    color: white;
}

div[data-testid="stSelectbox"] svg {
    color: white;
}

.stAlert {
    border-radius: 14px;
}
</style>
""", unsafe_allow_html=True)
