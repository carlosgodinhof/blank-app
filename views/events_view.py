from datetime import date, datetime, time, timedelta
import streamlit as st

from data_manager import (
    EVENT_STATUSES,
    EVENT_TYPES,
    PACE_OPTIONS,
    add_participant,
    delete_event,
    remove_participant,
    upsert_event,
)
from utils import build_ics_content, build_whatsapp_message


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
            st.markdown(
                f'<span class="card-badge" style="background-color:#EDE9FE; color:#5B21B6;">🚩 Pacer / Anfitrião: {ev["leader"]}</span>',
                unsafe_allow_html=True,
            )

        if ev.get("coffee_spot"):
            st.caption(f"☕ **Café pós-treino:** {ev['coffee_spot']}")

        if ev.get("description"):
            st.markdown(f"ℹ️ **Notas:** {ev['description']}")

        link_cols = st.columns(5 if ev.get("photos_url") else 4)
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
        if ev.get("photos_url"):
            with link_cols[4]:
                st.link_button("📸 Ver Fotos", ev["photos_url"], use_container_width=True)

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


def render_events_tab(events: list[dict], upcoming_events: list[dict], past_events: list[dict]):
    if st.session_state["is_admin"]:
        col_list, col_form = st.columns([1.55, 1.05], gap="large")
    else:
        col_list = st.container()
        col_form = None

    with col_list:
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

        races_events = [e for e in upcoming_events if e.get("type") == "Prova / Competição"]
        sub_upcoming, sub_races, sub_past = st.tabs(
            [
                f"🗓️ Próximos ({len(upcoming_events)})",
                f"🏁 Provas Alvo ({len(races_events)})",
                f"📜 Histórico ({len(past_events)})",
            ]
        )

        with sub_upcoming:
            filtered_upcoming = [e for e in upcoming_events if _matches_filters(e)]
            if not filtered_upcoming:
                st.info("Não existem próximos treinos para este filtro.")
            else:
                for ev in filtered_upcoming:
                    render_event_card(ev, is_past=False)

        with sub_races:
            filtered_races = [e for e in races_events if _matches_filters(e)]
            if not filtered_races:
                st.info("Sem provas alvo agendadas. Use o botão 'Eu vou!' nas provas para combinar boleias!")
            else:
                for ev in filtered_races:
                    render_event_card(ev, is_past=False)

        with sub_past:
            filtered_past = [e for e in past_events if _matches_filters(e)]
            if not filtered_past:
                st.info("Sem treinos anteriores registados para este filtro.")
            else:
                for ev in filtered_past:
                    render_event_card(ev, is_past=True)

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
                        value=event_to_edit.get("location", "Estacionamento à entrada da Praia da Barra")
                        if event_to_edit
                        else "Estacionamento à entrada da Praia da Barra",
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

                    coffee_spot = st.text_input(
                        "Café / Convívio pós-treino (opcional):",
                        value=event_to_edit.get("coffee_spot", "") if event_to_edit else "",
                        placeholder="ex: Café da Barra",
                    )
                    photos_url = st.text_input(
                        "Link Álbum de Fotos (opcional):",
                        value=event_to_edit.get("photos_url", "") if event_to_edit else "",
                        placeholder="https://photos.app.goo.gl/...",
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
                                "coffee_spot": coffee_spot.strip(),
                                "photos_url": photos_url.strip(),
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
