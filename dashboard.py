from datetime import timezone

import psycopg
import streamlit as st
from psycopg.rows import dict_row

from forecast import forecast_fill

MATERIALS = {"papel": "Papel", "plastico": "Plástico", "metal": "Metal"}

HISTORY_PER_COLLECTOR = 24

FORECAST_LABELS = {
    "full": "Já cheio",
    "insufficient": "Histórico insuficiente no ciclo atual",
    "stable": "Nível estável",
    "decreasing": "Nível em queda",
}

RECENT_HISTORY = """
    WITH latest_run AS (
        SELECT run_id
        FROM collector_readings
        WHERE run_id IS NOT NULL
        GROUP BY run_id
        ORDER BY min(reading_id) DESC
        LIMIT 1
    ), ranked AS (
        SELECT collector_id, measured_at, fill_level, cycle, event_type, reading_id,
               row_number() OVER (
                   PARTITION BY collector_id ORDER BY measured_at DESC, reading_id DESC
               ) AS position
        FROM collector_readings
        JOIN latest_run USING (run_id)
        WHERE collector_id = ANY(%s)
    )
    SELECT collector_id, measured_at, fill_level, cycle, event_type
    FROM ranked
    WHERE position <= %s
    ORDER BY measured_at, reading_id
"""

def load_history():
    with psycopg.connect(connect_timeout=2, row_factory=dict_row) as connection:
        return connection.execute(
            RECENT_HISTORY, (list(MATERIALS), HISTORY_PER_COLLECTOR)
        ).fetchall()

def forecast_collector(history):
    current_cycle = history[-1]["cycle"]
    last_emptying = max(
        (row["measured_at"] for row in history if row["event_type"] == "emptying"),
        default=None,
    )
    return forecast_fill(
        ((row["measured_at"], row["fill_level"])
         for row in history if row["cycle"] == current_cycle),
        cycle_started_at=last_emptying,
    )

def format_number(value):
    return f"{value:.1f}".replace(".", ",")

def priority(item):
    _, forecast = item
    minutes = forecast.minutes_to_full
    if forecast.status == "full":
        return (0, 0.0, -forecast.level)
    if minutes is not None:
        return (1, minutes, -forecast.level)
    return (2, 0.0, -forecast.level)

def show_recommendation(forecasts):
    st.subheader("Ordem recomendada de coleta")
    ordered = sorted(forecasts.items(), key=priority)
    for position, (collector, _) in enumerate(ordered, start=1):
        st.markdown(f"{position}\\. {MATERIALS[collector]}")

    collector, first = ordered[0]
    material = MATERIALS[collector]
    if first.status == "full":
        reason = f"{material} está cheio."
    elif first.minutes_to_full is not None:
        minutes = format_number(first.minutes_to_full)
        reason = f"{material} tem o menor tempo previsto até lotar ({minutes} min)."
    else:
        level = format_number(first.level)
        reason = f"Sem previsão disponível, {material.lower()} tem o maior nível atual ({level}%)."
    st.info(reason)

@st.fragment(run_every=0.5)
def show_dashboard():
    try:
        history = load_history()
    except psycopg.Error:
        st.warning("Aguardando o banco de dados. O painel tentará novamente.")
        return
    if not history:
        st.info("Aguardando as primeiras leituras da simulação.")
        return

    by_collector = {collector: [] for collector in MATERIALS}
    for row in history:
        by_collector[row["collector_id"]].append(row)
    forecasts = {
        collector: forecast_collector(rows)
        for collector, rows in by_collector.items() if rows
    }

    for column, (collector, material) in zip(st.columns(3), MATERIALS.items(), strict=True):
        with column:
            forecast = forecasts.get(collector)
            if forecast is None:
                st.metric(material, "—")
                st.caption("Aguardando leitura")
                continue
            st.metric(material, f"{format_number(forecast.level)}%")
            if forecast.status == "forecast":
                st.caption(f"Previsão: {format_number(forecast.minutes_to_full)} min até lotar")
            else:
                st.caption(FORECAST_LABELS[forecast.status])

    show_recommendation(forecasts)
    st.subheader("Histórico recente")
    st.line_chart(
        [
            {
                "Horário simulado (UTC)": row["measured_at"].astimezone(timezone.utc).isoformat(),
                "Ocupação (%)": float(row["fill_level"]),
                "Material": MATERIALS[row["collector_id"]],
            }
            for row in history
        ],
        x="Horário simulado (UTC)",
        y="Ocupação (%)",
        color="Material",
        height=300,
    )

st.set_page_config(page_title="Coleta seletiva inteligente", layout="wide")
st.title("Coleta seletiva inteligente em escolas públicas")
st.caption("Leituras e horários simulados. As previsões são exibidas em minutos simulados.")

show_dashboard()
