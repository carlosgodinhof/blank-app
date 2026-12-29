import uuid
from datetime import datetime, timedelta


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
    if ev.get("coffee_spot"):
        desc_parts.append(f"Café pós-treino: {ev['coffee_spot']}")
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
        f"🏃 *BARRA OCEAN RUNNERS — {ev.get('title', 'Treino')}*",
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
    if ev.get("coffee_spot"):
        lines.append(f"☕ *Café pós-treino:* {ev['coffee_spot']}")
    if ev.get("maps_url"):
        lines.append(f"🗺️ *Mapa:* {ev['maps_url']}")
    if ev.get("route_url"):
        lines.append(f"🧭 *Percurso:* {ev['route_url']}")
    if ev.get("photos_url"):
        lines.append(f"📸 *Fotos:* {ev['photos_url']}")
    if ev.get("description"):
        lines.append(f"ℹ️ *Notas:* {ev['description']}")

    participants = ev.get("participants", [])
    lines.append(f"🙌 *Confirmados:* {len(participants)}")
    return "\n".join(lines)
