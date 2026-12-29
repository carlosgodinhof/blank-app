import uuid
from datetime import date
import pandas as pd
import streamlit as st

from data_manager import save_polls


def render_polls_tab(polls: list[dict]):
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

                t_c1, t_c2, t_c3 = st.columns(3)
                if t_c1.button("🏖️ Percurso", use_container_width=True):
                    st.session_state["poll_q_tpl"] = "Qual o percurso para a Missa ao Domingo?"
                    st.session_state["poll_opts_tpl"] = "Paredão da Barra\nCosta Nova (ida e volta)\nMata da Gafanha"
                if t_c2.button("🍽️ Jantar", use_container_width=True):
                    st.session_state["poll_q_tpl"] = "Quando fazemos o próximo jantar de grupo?"
                    st.session_state["poll_opts_tpl"] = "Sexta-feira\nSábado\nDomingo ao almoço"
                if t_c3.button("🏁 Prova", use_container_width=True):
                    st.session_state["poll_q_tpl"] = "Qual a próxima prova oficial da equipa?"
                    st.session_state["poll_opts_tpl"] = "Meia Maratona de Aveiro\nCorrida da Praia da Barra\nSão Silvestre"

                with st.form("admin_new_poll_form", clear_on_submit=True):
                    poll_q = st.text_input(
                        "Pergunta da Votação:",
                        value=st.session_state.get("poll_q_tpl", ""),
                        placeholder="ex: Onde fazemos o treino de Sábado?",
                    )
                    poll_opts_raw = st.text_area(
                        "Opções de resposta (uma por linha):",
                        value=st.session_state.get("poll_opts_tpl", ""),
                        placeholder="Paredão da Barra\nCosta Nova\nParque da Cidade",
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
