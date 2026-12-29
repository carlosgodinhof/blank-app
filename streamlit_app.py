import base64
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from data_manager import (
    EVENT_STATUSES,
    EVENT_TYPES,
    PACE_OPTIONS,
    add_participant,
    add_run_log,
    delete_event,
    load_events,
    load_polls,
    load_run_logs,
    remove_participant,
    save_polls,
    upsert_event,
)

LOGO_PATH = Path(__file__).parent / "assets" / "logo.jpg"


def get_logo_base64() -> str:
    if LOGO_PATH.exists():
        return base64.b64encode(LOGO_PATH.read_bytes()).decode("utf-8")
    return ""


LOGO_B64 = get_logo_base64()


def build_ics_content(ev: dict) -> str:
    """Gera conteúdo .ics (iCalendar) para exportar o treino."""
    try:
        dt_start = datetime.strptime(f"{ev.get('date')} {ev.get('time', '19:30')}", "%Y-%m-%d %H:%M")
    except Exception:
        dt_start = datetime.now()
    dt_end = dt_start + timedelta(hours=1, minutes=30)

    uid = f"{ev.get('id', uuid.uuid4().hex[:8])}@runwithpleasure"
    summary = ev.get("title", "Treino Run With Pleasure").replace("\n", " ")
    location = (ev.get("location") or "A definir").replace("\n", " ")
    desc_parts = [
        f"Categoria: {ev.get('type', 'Treino')}",
        f"Distância: {ev.get('distance') or 'Livre'}",
        f"Ritmo: {ev.get('pace') or 'Todos os ritmos'}",
    ]
    if ev.get("leader"):
        desc_parts.append(f"Pacer/Líder: {ev['leader']}")
    if ev.get("maps_url"):
        desc_parts.append(f"Mapa: {ev['maps_url']}")
    if ev.get("route_url"):
        desc_parts.append(f"Percurso: {ev['route_url']}")
    if ev.get("description"):
        desc_parts.append(f"Notas: {ev['description']}")
    description = "\\n".join(desc_parts)

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Run With Pleasure//PT",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}",
        f"DTSTART:{dt_start.strftime('%Y%m%dT%H%M%S')}",
        f"DTEND:{dt_end.strftime('%Y%m%dT%H%M%S')}",
        f"SUMMARY:{summary}",
        f"LOCATION:{location}",
        f"DESCRIPTION:{description}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines)


def build_whatsapp_message(ev: dict) -> str:
    """Gera mensagem formatada pronta a colar no WhatsApp."""
    status_emoji = {"Confirmado": "✅", "Alterado": "⚠️", "Cancelado": "❌"}.get(
        ev.get("status", "Confirmado"), "✅"
    )
    lines = [
        f"🏃 *RUN WITH PLEASURE — {ev.get('title', 'Treino')}*",
        f"{status_emoji} *Estado:* {ev.get('status', 'Confirmado')}",
        f"📅 *Data:* {ev.get('date', 'A definir')} às {ev.get('time', '19:30')}",
        f"📍 *Local:* {ev.get('location') or 'A definir'}",
    ]
    if ev.get("distance"):
        lines.append(f"📏 *Distância:* {ev['distance']}")
    if ev.get("pace"):
        lines.append(f"⚡ *Ritmo:* {ev['pace']}")
    if ev.get("leader"):
        lines.append(f"🚩 *Pacer/Líder:* {ev['leader']}")
    if ev.get("maps_url"):
        lines.append(f"🗺️ *Mapa:* {ev['maps_url']}")
    if ev.get("route_url"):
        lines.append(f"🧭 *Percurso:* {ev['route_url']}")
    if ev.get("description"):
        lines.append(f"ℹ️ *Notas:* {ev['description']}")

    participants = ev.get("participants", [])
    lines.append(f"🙌 *Confirmados:* {len(participants)}")
    return "\n".join(lines)


# -------------------------------------------------------------
# 1. Configuração da Página
# -------------------------------------------------------------
st.set_page_config(
    page_title="RUN WITH PLEASURE",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🏃",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -------------------------------------------------------------
# 2. Esconder Menus Padrão do Streamlit & Estilos Profissionais
# -------------------------------------------------------------
CUSTOM_CSS = """
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none !important;}
    div[data-testid="stDecoration"] {visibility: hidden; height: 0px;}
    div[data-testid="stStatusWidget"] {visibility: hidden;}

    .hero-container {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border-radius: 14px;
        padding: 24px 28px;
        margin-bottom: 24px;
        color: #F8FAFC;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
    }
    .hero-brand {
        display: flex;
        align-items: center;
        gap: 18px;
    }
    .hero-logo {
        width: 78px;
        height: 78px;
        border-radius: 50%;
        object-fit: cover;
        background: #FFFFFF;
        padding: 3px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
        flex-shrink: 0;
    }
    .hero-title {
        font-size: 2.1rem;
        font-weight: 800;
        margin-bottom: 4px;
        letter-spacing: -0.5px;
    }
    .hero-subtitle {
        color: #94A3B8;
        font-size: 0.95rem;
    }
    .metric-badge {
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.15);
        border-radius: 10px;
        padding: 10px 16px;
        text-align: center;
    }
    .metric-val {
        font-size: 1.4rem;
        font-weight: 700;
        color: #38BDF8;
    }
    .metric-lbl {
        font-size: 0.75rem;
        color: #CBD5E1;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .card-badge {
        font-size: 0.75rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 9999px;
        display: inline-block;
        margin-right: 6px;
        margin-bottom: 6px;
    }
    .next-highlight {
        background: linear-gradient(135deg, #FFF7ED 0%, #FFEDD5 100%);
        border: 1px solid #FDBA74;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 18px;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# -------------------------------------------------------------
# 3. Gestão de Segurança & Acesso Admin
# -------------------------------------------------------------
try:
    DEFAULT_ADMIN_PIN = str(st.secrets.get("ADMIN_PIN", "1234"))
except Exception:
    DEFAULT_ADMIN_PIN = "1234"

if "is_admin" not in st.session_state:
    st.session_state["is_admin"] = False

with st.sidebar:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width=140)
    st.markdown("### 🔐 Acesso à Gestão")
    if not st.session_state["is_admin"]:
        st.caption("Área reservada aos organizadores para criação/edição de treinos e votações.")
        pin_input = st.text_input("PIN de Administrador:", type="password", key="admin_pin_input")
        if st.button("Entrar como Organizador", use_container_width=True, type="primary"):
            if pin_input.strip() == DEFAULT_ADMIN_PIN:
                st.session_state["is_admin"] = True
                st.success("Acesso de Organizador concedido!")
                st.rerun()
            else:
                st.error("PIN incorreto.")
    else:
        st.success("🟢 Modo Organizador Ativo")
        if st.button("Sair da Administração", use_container_width=True):
            st.session_state["is_admin"] = False
            st.session_state.pop("editing_event_id", None)
            st.session_state.pop("confirm_delete_id", None)
            st.rerun()
    st.divider()
    st.caption("RUN WITH PLEASURE • Comunidade de Treinos")

# -------------------------------------------------------------
# 4. Carregamento de Dados
# -------------------------------------------------------------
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

# -------------------------------------------------------------
# 5. Topo / Hero Banner
# -------------------------------------------------------------
logo_img_html = (
    f'<img src="data:image/jpeg;base64,{LOGO_B64}" alt="Run With Pleasure Logo" class="hero-logo" />'
    if LOGO_B64
    else ""
)

hero_html = f"""
<div class="hero-container">
    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;">
        <div class="hero-brand">
            {logo_img_html}
            <div>
                <div class="hero-title">RUN WITH PLEASURE</div>
                <div class="hero-subtitle">Plataforma Oficial de Treinos Semanais, Eventos e Decisões de Grupo</div>
            </div>
        </div>
        <div style="display: flex; gap: 12px;">
            <div class="metric-badge">
                <div class="metric-val">{len(upcoming_events)}</div>
                <div class="metric-lbl">Próximos Treinos</div>
            </div>
            <div class="metric-badge">
                <div class="metric-val">{len(polls)}</div>
                <div class="metric-lbl">Votações</div>
            </div>
        </div>
    </div>
</div>
"""
st.markdown(hero_html, unsafe_allow_html=True)

if st.session_state["is_admin"]:
    st.info("🛠️ **Modo Organizador Ativo**: Pode adicionar, editar, duplicar ou remover eventos e gerir votações.")


def render_event_card(ev: dict, is_past: bool = False):
    """Renderiza o cartão completo de um evento com RSVP, links, partilha e ações de admin."""
    ev_id = ev["id"]
    ev_type = ev.get("type", "Treino Semanal")
    ev_status = ev.get("status", "Confirmado")

    type_colors = {
        "Treino Semanal": ("#E0F2FE", "#0369A1"),
        "Treino Longo": ("#FFEDD5", "#C2410C"),
        "Prova / Competição": ("#FEE2E2", "#B91C1C"),
        "Convívio": ("#DCFCE7", "#15803D"),
    }
    bg_color, text_color = type_colors.get(ev_type, ("#E0F2FE", "#0369A1"))

    status_colors = {
        "Confirmado": ("#DCFCE7", "#15803D"),
        "Alterado": ("#FEF3C7", "#B45309"),
        "Cancelado": ("#FEE2E2", "#B91C1C"),
    }
    st_bg, st_txt = status_colors.get(ev_status, ("#DCFCE7", "#15803D"))

    with st.container(border=True):
        head_col, action_col = st.columns([3.2, 1.3] if st.session_state["is_admin"] else [1, 0.01])

        with head_col:
            st.markdown(
                f'<span class="card-badge" style="background-color: {bg_color}; color: {text_color};">{ev_type}</span>'
                f'<span class="card-badge" style="background-color: {st_bg}; color: {st_txt};">{ev_status}</span>',
                unsafe_allow_html=True,
            )
            st.markdown(f"### {ev.get('title', 'Treino')}")

        if st.session_state["is_admin"]:
            with action_col:
                b_edit, b_dup, b_del = st.columns(3)
                with b_edit:
                    if st.button("✏️", key=f"edit_ev_{ev_id}", help="Editar treino"):
                        st.session_state["editing_event_id"] = ev_id
                        st.session_state.pop("confirm_delete_id", None)
                        st.rerun()
                with b_dup:
                    if st.button("📋", key=f"dup_ev_{ev_id}", help="Duplicar treino (+7 dias)"):
                        try:
                            new_date = (datetime.strptime(ev["date"], "%Y-%m-%d").date() + timedelta(days=7)).strftime(
                                "%Y-%m-%d"
                            )
                        except Exception:
                            new_date = date.today().strftime("%Y-%m-%d")
                        dup_item = dict(ev)
                        dup_item.pop("id", None)
                        dup_item["date"] = new_date
                        dup_item["participants"] = []
                        dup_item["status"] = "Confirmado"
                        upsert_event(dup_item)
                        st.success(f"Treino duplicado para {new_date}!")
                        st.rerun()
                with b_del:
                    if st.button("🗑️", key=f"del_ev_{ev_id}", help="Eliminar treino"):
                        st.session_state["confirm_delete_id"] = ev_id
                        st.rerun()

        # Confirmação segura ao eliminar
        if st.session_state["is_admin"] and st.session_state.get("confirm_delete_id") == ev_id:
            st.warning(f"Tem a certeza que deseja eliminar **{ev.get('title')}**?")
            c_yes, c_no = st.columns(2)
            with c_yes:
                if st.button("Sim, eliminar", key=f"confirm_del_yes_{ev_id}", type="primary", use_container_width=True):
                    delete_event(ev_id)
                    st.session_state.pop("confirm_delete_id", None)
                    if st.session_state.get("editing_event_id") == ev_id:
                        st.session_state.pop("editing_event_id", None)
                    st.success("Evento removido.")
                    st.rerun()
            with c_no:
                if st.button("Cancelar", key=f"confirm_del_no_{ev_id}", use_container_width=True):
                    st.session_state.pop("confirm_delete_id", None)
                    st.rerun()

        # Informações estruturadas
        info_c1, info_c2, info_c3, info_c4 = st.columns(4)
        with info_c1:
            st.markdown(f"📅 **Data & Hora:**\n{ev.get('date') or 'A definir'} às {ev.get('time') or '19:30'}")
        with info_c2:
            st.markdown(f"📍 **Local:**\n{ev.get('location') or 'A definir'}")
        with info_c3:
            st.markdown(f"📏 **Distância:**\n{ev.get('distance') or 'Livre'}")
        with info_c4:
            st.markdown(f"⚡ **Ritmo / Nível:**\n{ev.get('pace') or 'Todos os ritmos'}")

        if ev.get("leader"):
            st.caption(f"🚩 **Pacer / Líder:** {ev['leader']}")

        if ev.get("description"):
            st.markdown(f"ℹ️ **Notas:** {ev['description']}")

        # Botões de links e partilha rápida
        link_cols = st.columns(4)
        with link_cols[0]:
            if ev.get("maps_url"):
                st.link_button("🗺️ Ver no Mapa", ev["maps_url"], use_container_width=True)
        with link_cols[1]:
            if ev.get("route_url"):
                st.link_button("🧭 Ver Percurso", ev["route_url"], use_container_width=True)
        with link_cols[2]:
            st.download_button(
                "📆 Calendário (.ics)",
                data=build_ics_content(ev),
                file_name=f"treino_{ev.get('date', 'rwp')}_{ev_id}.ics",
                mime="text/calendar",
                key=f"ics_{ev_id}",
                use_container_width=True,
            )
        with link_cols[3]:
            with st.popover("📲 WhatsApp", use_container_width=True):
                st.caption("Copie a mensagem abaixo para o grupo:")
                st.code(build_whatsapp_message(ev), language=None)

        # Secção RSVP ("Eu vou!")
        participants = ev.get("participants", [])
        max_p = ev.get("max_participants", 0)
        count_label = f"{len(participants)}/{max_p}" if max_p > 0 else f"{len(participants)}"

        st.divider()
        rsvp_header = f"🙌 **Confirmados ({count_label})**"
        if max_p > 0 and len(participants) >= max_p:
            rsvp_header += " — *Vagas esgotadas*"
        st.markdown(rsvp_header)

        if participants:
            grouped_rsvp = {}
            for p in participants:
                grp = p.get("pace") or "Ritmo livre"
                grouped_rsvp.setdefault(grp, []).append(p["name"])
            for grp_name, names in grouped_rsvp.items():
                st.markdown(f"- **{grp_name}:** {', '.join(names)}")
        else:
            st.caption("Ainda sem confirmações. Seja o primeiro!")

        if not is_past and ev_status != "Cancelado":
            with st.expander("✋ Eu vou! (Confirmar presença)"):
                with st.form(f"rsvp_form_{ev_id}", clear_on_submit=True):
                    rc1, rc2, rc3 = st.columns([1.5, 1.3, 1])
                    with rc1:
                        rsvp_name = st.text_input("O seu nome:", placeholder="ex: João Silva", key=f"rsvp_name_{ev_id}")
                    with rc2:
                        rsvp_pace = st.selectbox(
                            "Subgrupo / Ritmo:",
                            ["Ritmo livre"] + PACE_OPTIONS,
                            key=f"rsvp_pace_{ev_id}",
                        )
                    with rc3:
                        st.write("")
                        rsvp_sub = st.form_submit_button("Confirmar", type="primary", use_container_width=True)
                    if rsvp_sub:
                        chosen_pace = "" if rsvp_pace == "Ritmo livre" else rsvp_pace
                        ok, msg = add_participant(ev_id, rsvp_name, chosen_pace)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

                if participants:
                    rem_name = st.selectbox(
                        "Remover presença:",
                        [""] + [p["name"] for p in participants],
                        key=f"rem_sel_{ev_id}",
                    )
                    if rem_name and st.button("Cancelar minha presença", key=f"rem_btn_{ev_id}"):
                        if remove_participant(ev_id, rem_name):
                            st.info(f"Presença de {rem_name} removida.")
                            st.rerun()


# -------------------------------------------------------------
# 6. Abas Principais
# -------------------------------------------------------------
tab_events, tab_evolution, tab_polls = st.tabs(["📅 Eventos & Treinos", "📈 Evolução", "🗳️ Votações"])

# =============================================================
# ABA 1: EVENTOS & TREINOS
# =============================================================
with tab_events:
    if st.session_state["is_admin"]:
        col_list, col_form = st.columns([1.55, 1.05], gap="large")
    else:
        col_list = st.container()
        col_form = None

    with col_list:
        # Destaque do Próximo Treino
        if upcoming_events:
            nxt = upcoming_events[0]
            nxt_count = len(nxt.get("participants", []))
            st.markdown(
                f"""
                <div class="next-highlight">
                    <div style="font-size:0.8rem; font-weight:700; color:#C2410C; text-transform:uppercase; letter-spacing:0.5px;">
                        🔥 Próximo Treino em Destaque
                    </div>
                    <div style="font-size:1.25rem; font-weight:800; color:#1E293B; margin:4px 0;">
                        {nxt.get('title')} — {nxt.get('date')} às {nxt.get('time')}
                    </div>
                    <div style="font-size:0.9rem; color:#475569;">
                        📍 {nxt.get('location') or 'A definir'} &nbsp;|&nbsp;
                        📏 {nxt.get('distance') or 'Livre'} &nbsp;|&nbsp;
                        🙌 {nxt_count} confirmado(s)
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Barra de pesquisa + filtro por categoria
        f_col1, f_col2 = st.columns([1.6, 1])
        with f_col1:
            search_query = st.text_input(
                "Pesquisar:",
                placeholder="🔍 Pesquisar por título ou local...",
                label_visibility="collapsed",
                key="search_events_input",
            ).strip().lower()
        with f_col2:
            filter_type = st.selectbox(
                "Filtrar:",
                ["Todos"] + EVENT_TYPES,
                key="filter_type_select",
                label_visibility="collapsed",
            )

        def _matches_filters(ev: dict) -> bool:
            if filter_type != "Todos" and ev.get("type") != filter_type:
                return False
            if search_query:
                haystack = f"{ev.get('title', '')} {ev.get('location', '')} {ev.get('leader', '')}".lower()
                if search_query not in haystack:
                    return False
            return True

        sub_upcoming, sub_past = st.tabs([f"🗓️ Próximos ({len(upcoming_events)})", f"📜 Histórico ({len(past_events)})"])

        with sub_upcoming:
            filtered_upcoming = [e for e in upcoming_events if _matches_filters(e)]
            if not filtered_upcoming:
                st.info("Não existem próximos treinos para este filtro.")
            else:
                for ev in filtered_upcoming:
                    render_event_card(ev, is_past=False)

        with sub_past:
            filtered_past = [e for e in past_events if _matches_filters(e)]
            if not filtered_past:
                st.info("Sem treinos anteriores registados para este filtro.")
            else:
                for ev in filtered_past:
                    render_event_card(ev, is_past=True)

    # Formulário de Criação/Edição (exibido apenas se Admin)
    if col_form:
        with col_form:
            editing_id = st.session_state.get("editing_event_id")
            event_to_edit = next((e for e in events if e["id"] == editing_id), None) if editing_id else None

            with st.container(border=True):
                if event_to_edit:
                    st.subheader("✏️ Editar Evento")
                    st.caption(f"A modificar: **{event_to_edit['title']}**")
                else:
                    st.subheader("➕ Criar Novo Treino / Evento")

                with st.form("admin_event_form", clear_on_submit=False):
                    title = st.text_input(
                        "Nome do Evento / Treino:",
                        value=event_to_edit["title"] if event_to_edit else "",
                    )

                    c_cat, c_st = st.columns(2)
                    with c_cat:
                        type_idx = (
                            EVENT_TYPES.index(event_to_edit["type"])
                            if event_to_edit and event_to_edit.get("type") in EVENT_TYPES
                            else 0
                        )
                        selected_type = st.selectbox("Categoria:", EVENT_TYPES, index=type_idx)
                    with c_st:
                        st_idx = (
                            EVENT_STATUSES.index(event_to_edit["status"])
                            if event_to_edit and event_to_edit.get("status") in EVENT_STATUSES
                            else 0
                        )
                        selected_status = st.selectbox("Estado:", EVENT_STATUSES, index=st_idx)

                    try:
                        def_date = (
                            datetime.strptime(event_to_edit["date"], "%Y-%m-%d").date()
                            if event_to_edit
                            else date.today()
                        )
                    except Exception:
                        def_date = date.today()

                    try:
                        def_time = (
                            datetime.strptime(event_to_edit["time"], "%H:%M").time()
                            if event_to_edit
                            else time(19, 30)
                        )
                    except Exception:
                        def_time = time(19, 30)

                    c_d, c_t = st.columns(2)
                    with c_d:
                        ev_date = st.date_input("Data:", value=def_date)
                    with c_t:
                        ev_time = st.time_input("Hora:", value=def_time)

                    location = st.text_input(
                        "Local de Encontro:",
                        value=event_to_edit.get("location", "") if event_to_edit else "",
                    )
                    maps_url = st.text_input(
                        "Link Google Maps (opcional):",
                        value=event_to_edit.get("maps_url", "") if event_to_edit else "",
                        placeholder="https://maps.google.com/...",
                    )
                    route_url = st.text_input(
                        "Link Percurso Strava/Komoot/GPX (opcional):",
                        value=event_to_edit.get("route_url", "") if event_to_edit else "",
                        placeholder="https://www.strava.com/routes/...",
                    )

                    c_dist, c_pace = st.columns(2)
                    with c_dist:
                        distance = st.text_input(
                            "Distância (ex: 10 km):",
                            value=event_to_edit.get("distance", "") if event_to_edit else "",
                        )
                    with c_pace:
                        cur_pace = event_to_edit.get("pace", "Todos os ritmos") if event_to_edit else "Todos os ritmos"
                        pace_idx = PACE_OPTIONS.index(cur_pace) if cur_pace in PACE_OPTIONS else 0
                        pace = st.selectbox("Ritmo / Nível:", PACE_OPTIONS, index=pace_idx)

                    c_lead, c_max = st.columns(2)
                    with c_lead:
                        leader = st.text_input(
                            "Pacer / Líder (opcional):",
                            value=event_to_edit.get("leader", "") if event_to_edit else "",
                        )
                    with c_max:
                        max_participants = st.number_input(
                            "Limite de vagas (0 = ilimitado):",
                            min_value=0,
                            step=1,
                            value=int(event_to_edit.get("max_participants", 0)) if event_to_edit else 0,
                        )

                    description = st.text_area(
                        "Observações importantes:",
                        value=event_to_edit.get("description", "") if event_to_edit else "",
                    )

                    btn_text = "💾 Salvar Alterações" if event_to_edit else "🚀 Publicar Evento"
                    submitted = st.form_submit_button(btn_text, use_container_width=True, type="primary")

                    if submitted:
                        if not title.strip():
                            st.error("O título do evento é obrigatório.")
                        else:
                            payload = {
                                "title": title.strip(),
                                "type": selected_type,
                                "status": selected_status,
                                "date": ev_date.strftime("%Y-%m-%d"),
                                "time": ev_time.strftime("%H:%M"),
                                "location": location.strip(),
                                "maps_url": maps_url.strip(),
                                "route_url": route_url.strip(),
                                "distance": distance.strip(),
                                "pace": pace,
                                "leader": leader.strip(),
                                "max_participants": int(max_participants),
                                "description": description.strip(),
                            }
                            if event_to_edit:
                                payload["id"] = event_to_edit["id"]
                                st.session_state.pop("editing_event_id", None)

                            upsert_event(payload)
                            st.success("Guardado com sucesso!")
                            st.rerun()

                if event_to_edit:
                    if st.button("Cancelar Edição", use_container_width=True):
                        st.session_state.pop("editing_event_id", None)
                        st.rerun()


# =============================================================
# ABA 2: EVOLUÇÃO DOS ATLETAS
# =============================================================
with tab_evolution:
    run_logs = load_run_logs()
    ev_col_list, ev_col_form = st.columns([1.5, 1.1], gap="large")

    with ev_col_form:
        with st.container(border=True):
            st.subheader("🏃 Registar Treino Feito")
            st.caption("Registe a sua corrida para acompanhar a sua evolução e somar km ao grupo!")
            with st.form("log_run_form", clear_on_submit=True):
                athlete_name = st.text_input("Nome do Atleta:", placeholder="ex: Maria Costa")
                lc1, lc2 = st.columns(2)
                with lc1:
                    run_dt = st.date_input("Data:", value=date.today())
                with lc2:
                    dist_km = st.number_input("Distância (km):", min_value=0.5, max_value=200.0, value=8.0, step=0.5)

                lc3, lc4 = st.columns(2)
                with lc3:
                    run_pace = st.text_input("Ritmo médio (opcional):", placeholder="ex: 5:25/km")
                with lc4:
                    feeling = st.selectbox("Sensação:", ["😊 Fácil", "💪 Bom", "🔥 Duro", "🏆 Épico"])

                run_notes = st.text_input("Notas (opcional):", placeholder="ex: Missa ao Domingo na Barra!")
                if st.form_submit_button("💾 Registar Treino", type="primary", use_container_width=True):
                    ok, msg = add_run_log(
                        athlete_name=athlete_name,
                        run_date=run_dt.strftime("%Y-%m-%d"),
                        distance_km=dist_km,
                        pace=run_pace,
                        feeling=feeling,
                        notes=run_notes,
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with ev_col_list:
        st.subheader("📊 Evolução da Comunidade")
        if not run_logs:
            st.info("Ainda não existem treinos registados. Seja o primeiro a registar no formulário ao lado!")
        else:
            df_logs = pd.DataFrame(run_logs)
            total_km = df_logs["distance_km"].sum()
            total_runs = len(df_logs)
            unique_athletes = df_logs["athlete"].nunique()

            m1, m2, m3 = st.columns(3)
            m1.metric("Km da Comunidade", f"{total_km:.1f} km")
            m2.metric("Treinos Registados", total_runs)
            m3.metric("Atletas Ativos", unique_athletes)

            st.markdown("#### 🏆 Resumo por Atleta")
            summary = (
                df_logs.groupby("athlete", as_index=False)
                .agg(
                    Treinos=("id", "count"),
                    Total_km=("distance_km", "sum"),
                    Ultimo_Treino=("date", "max"),
                )
                .sort_values("Total_km", ascending=False)
            )
            summary["Total_km"] = summary["Total_km"].round(1)
            st.dataframe(summary, use_container_width=True, hide_index=True)

            st.bar_chart(summary.set_index("athlete")["Total_km"])

            with st.expander("📜 Últimos Registos"):
                recent = df_logs.sort_values(["date", "created_at"], ascending=False).head(15)
                for _, row in recent.iterrows():
                    pace_part = f" • {row['pace']}" if row.get("pace") else ""
                    notes_part = f" — *{row['notes']}*" if row.get("notes") else ""
                    st.markdown(
                        f"**{row['athlete']}** ({row['date']}): **{row['distance_km']} km**{pace_part} ({row['feeling']}){notes_part}"
                    )


# =============================================================
# ABA 3: VOTAÇÕES
# =============================================================
with tab_polls:
    if st.session_state["is_admin"]:
        col_poll_list, col_poll_form = st.columns([1.5, 1.1], gap="large")
    else:
        col_poll_list = st.container()
        col_poll_form = None

    with col_poll_list:
        st.subheader("🗳️ Decisões & Votações em Curso")

        if not polls:
            st.info("Nenhuma votação ativa de momento.")
        else:
            for poll in polls:
                with st.container(border=True):
                    p_head, p_del = st.columns([3, 1] if st.session_state["is_admin"] else [1, 0.01])
                    with p_head:
                        st.markdown(f"#### ❓ {poll.get('question')}")
                        st.caption(f"Aberta em: {poll.get('created_at', 'N/D')}")

                    if st.session_state["is_admin"]:
                        with p_del:
                            if st.button("🗑️ Fechar", key=f"del_poll_btn_{poll['id']}", help="Remover votação"):
                                polls = [p for p in polls if p["id"] != poll["id"]]
                                save_polls(polls)
                                st.success("Votação encerrada.")
                                st.rerun()

                    options = poll.get("options", [])
                    total_votes = sum(opt.get("votes", 0) for opt in options)

                    st.markdown("**Escolha a sua opção:**")
                    sel_idx = st.radio(
                        "Opções:",
                        options=range(len(options)),
                        format_func=lambda i: options[i]["text"],
                        key=f"vote_radio_{poll['id']}",
                        label_visibility="collapsed",
                    )

                    if st.button("Confirmar Voto", key=f"submit_vote_{poll['id']}", type="primary"):
                        options[sel_idx]["votes"] = options[sel_idx].get("votes", 0) + 1
                        save_polls(polls)
                        st.success("Obrigado! O seu voto foi contabilizado.")
                        st.rerun()

                    st.divider()
                    st.caption(f"📊 **Resultados em Tempo Real** ({total_votes} votos registados)")

                    if total_votes > 0:
                        df_chart = pd.DataFrame(
                            [{"Opção": o["text"], "Votos": o.get("votes", 0)} for o in options]
                        )
                        st.bar_chart(df_chart.set_index("Opção"))
                    else:
                        for opt in options:
                            st.write(f"- {opt['text']}: 0 votos")

    if col_poll_form:
        with col_poll_form:
            with st.container(border=True):
                st.subheader("➕ Lançar Nova Votação")
                st.caption("Crie uma sondagem para o grupo escolher horários, percursos ou pontos de encontro.")

                with st.form("admin_new_poll_form", clear_on_submit=True):
                    poll_q = st.text_input("Pergunta da Votação:", placeholder="ex: Onde fazemos o treino de Sábado?")
                    poll_opts_raw = st.text_area(
                        "Opções de resposta (uma por linha):",
                        placeholder="Marginal\nParque da Cidade\nFoz do Douro",
                        height=120,
                    )
                    submit_poll = st.form_submit_button("🚀 Abrir Votação", use_container_width=True, type="primary")

                    if submit_poll:
                        clean_q = poll_q.strip()
                        opts_list = [line.strip() for line in poll_opts_raw.splitlines() if line.strip()]

                        if not clean_q:
                            st.error("Insira a pergunta.")
                        elif len(opts_list) < 2:
                            st.error("Forneça pelo menos 2 opções de resposta.")
                        else:
                            new_poll = {
                                "id": str(uuid.uuid4())[:8],
                                "question": clean_q,
                                "options": [{"text": op, "votes": 0} for op in opts_list],
                                "active": True,
                                "created_at": date.today().strftime("%Y-%m-%d"),
                            }
                            polls.append(new_poll)
                            save_polls(polls)
                            st.success("Votação publicada com sucesso!")
                            st.rerun()

# Acesso rápido ao modo organizador no rodapé (caso a barra lateral esteja recolhida)
st.divider()
if not st.session_state["is_admin"]:
    with st.expander("🔐 Acesso de Organizador"):
        pin_footer = st.text_input("PIN de Administrador:", type="password", key="admin_pin_footer")
        if st.button("Entrar como Organizador", key="btn_admin_footer", type="primary"):
            if pin_footer.strip() == DEFAULT_ADMIN_PIN:
                st.session_state["is_admin"] = True
                st.success("Acesso de Organizador concedido!")
                st.rerun()
            else:
                st.error("PIN incorreto.")
else:
    if st.button("Sair do Modo Organizador", key="btn_logout_footer"):
        st.session_state["is_admin"] = False
        st.session_state.pop("editing_event_id", None)
        st.session_state.pop("confirm_delete_id", None)
        st.rerun()
