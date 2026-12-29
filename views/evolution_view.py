from datetime import date
import pandas as pd
import streamlit as st

from data_manager import add_run_log, load_run_logs

MONTHLY_GOAL_KM = 500.0


def _get_athlete_badges(runs_count: int, total_km: float) -> list[str]:
    badges = []
    if runs_count >= 1:
        badges.append("🏅 1º Treino")
    if runs_count >= 5:
        badges.append("🔥 5+ Treinos")
    if total_km >= 50:
        badges.append("🌊 50 km na Barra")
    if total_km >= 100:
        badges.append("🏆 100+ km")
    return badges


def render_evolution_tab():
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
            current_month = date.today().strftime("%Y-%m")
            month_km = df_logs[df_logs["date"].astype(str).str.startswith(current_month)]["distance_km"].sum()

            # Desafio Mensal Coletivo
            progress_pct = min(1.0, float(month_km) / MONTHLY_GOAL_KM)
            st.markdown(f"**🎯 Desafio Mensal ({current_month}):** {month_km:.1f} / {MONTHLY_GOAL_KM:.0f} km")
            st.progress(progress_pct)

            total_km = df_logs["distance_km"].sum()
            total_runs = len(df_logs)
            unique_athletes = df_logs["athlete"].nunique()

            m1, m2, m3 = st.columns(3)
            m1.metric("Km da Comunidade", f"{total_km:.1f} km")
            m2.metric("Treinos Registados", total_runs)
            m3.metric("Atletas Ativos", unique_athletes)

            # Filtro por Atleta + Crachás
            athletes_list = sorted(df_logs["athlete"].unique().tolist())
            selected_athlete = st.selectbox("👤 Perfil do Atleta:", ["Todos"] + athletes_list)

            if selected_athlete != "Todos":
                df_ath = df_logs[df_logs["athlete"] == selected_athlete]
                ath_runs = len(df_ath)
                ath_km = df_ath["distance_km"].sum()
                ath_month_km = df_ath[df_ath["date"].astype(str).str.startswith(current_month)]["distance_km"].sum()

                with st.container(border=True):
                    st.markdown(f"#### 👤 {selected_athlete}")
                    ac1, ac2, ac3 = st.columns(3)
                    ac1.metric("Treinos", ath_runs)
                    ac2.metric("Total Acumulado", f"{ath_km:.1f} km")
                    ac3.metric("Este Mês", f"{ath_month_km:.1f} km")
                    badges = _get_athlete_badges(ath_runs, ath_km)
                    if badges:
                        st.markdown("**Conquistas:** " + " &nbsp; ".join(badges))

                display_df = df_ath
            else:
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
                display_df = df_logs

            with st.expander("📜 Últimos Registos"):
                recent = display_df.sort_values(["date", "created_at"], ascending=False).head(15)
                for _, row in recent.iterrows():
                    pace_part = f" • {row['pace']}" if row.get("pace") else ""
                    notes_part = f" — *{row['notes']}*" if row.get("notes") else ""
                    st.markdown(
                        f"**{row['athlete']}** ({row['date']}): **{row['distance_km']} km**{pace_part} ({row['feeling']}){notes_part}"
                    )
