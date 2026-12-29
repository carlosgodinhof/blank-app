from datetime import date
from pathlib import Path
import streamlit as st

from data_manager import load_events, load_polls
from ui_styles import CUSTOM_CSS, build_hero_html, get_logo_base64
from views.events_view import render_events_tab
from views.evolution_view import render_evolution_tab
from views.polls_view import render_polls_tab

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"
LOGO_B64 = get_logo_base64(LOGO_PATH)

st.set_page_config(
    page_title="BARRA OCEAN RUNNERS",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🏃",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

try:
    DEFAULT_ADMIN_PIN = str(st.secrets.get("ADMIN_PIN", "1234"))
except Exception:
    DEFAULT_ADMIN_PIN = "1234"

if "is_admin" not in st.session_state:
    st.session_state["is_admin"] = False


def _login_admin(pin: str):
    if pin.strip() == DEFAULT_ADMIN_PIN:
        st.session_state["is_admin"] = True
        st.success("Acesso de Organizador concedido!")
        st.rerun()
    else:
        st.error("PIN incorreto.")


def _logout_admin():
    st.session_state["is_admin"] = False
    st.session_state.pop("editing_event_id", None)
    st.session_state.pop("confirm_delete_id", None)
    st.rerun()


with st.sidebar:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width=140)
    st.markdown("### 🔐 Acesso à Gestão")
    if not st.session_state["is_admin"]:
        st.caption("Área reservada aos organizadores para criação/edição de treinos e votações.")
        pin_input = st.text_input("PIN de Administrador:", type="password", key="admin_pin_input")
        if st.button("Entrar como Organizador", use_container_width=True, type="primary"):
            _login_admin(pin_input)
    else:
        st.success("🟢 Modo Organizador Ativo")
        if st.button("Sair da Administração", use_container_width=True):
            _logout_admin()
    st.divider()
    st.caption("BARRA OCEAN RUNNERS • Praia da Barra, Aveiro")
    st.link_button("📸 Instagram", "https://www.instagram.com/barraocean.runners?stkn=cGlkcDF3c3Q1Znh2", use_container_width=True)
    st.link_button("🧡 Clube Strava", "https://www.strava.com/clubs/1142497", use_container_width=True)

events = load_events()
polls = load_polls()

today_str = date.today().strftime("%Y-%m-%d")
upcoming_events = sorted(
    [e for e in events if e.get("date", "") >= today_str],
    key=lambda x: (x.get("date", ""), x.get("time", "")),
)
past_events = sorted(
    [e for e in events if e.get("date", "") < today_str],
    key=lambda x: (x.get("date", ""), x.get("time", "")),
    reverse=True,
)

st.markdown(build_hero_html(LOGO_B64, len(upcoming_events), len(polls)), unsafe_allow_html=True)

if st.session_state["is_admin"]:
    st.info("🛠️ **Modo Organizador Ativo**: Pode adicionar, editar, duplicar ou remover eventos e gerir votações.")

tab_events, tab_evolution, tab_polls = st.tabs(["📅 Eventos & Treinos", "📈 Evolução", "🗳️ Votações"])

with tab_events:
    render_events_tab(events, upcoming_events, past_events)

with tab_evolution:
    render_evolution_tab()

with tab_polls:
    render_polls_tab(polls)

st.divider()
if not st.session_state["is_admin"]:
    with st.expander("🔐 Acesso de Organizador"):
        pin_footer = st.text_input("PIN de Administrador:", type="password", key="admin_pin_footer")
        if st.button("Entrar como Organizador", key="btn_admin_footer", type="primary"):
            _login_admin(pin_footer)
else:
    if st.button("Sair do Modo Organizador", key="btn_logout_footer"):
        _logout_admin()
