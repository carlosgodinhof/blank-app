import json
import os
import tempfile
import uuid
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
EVENTS_FILE = os.path.join(DATA_DIR, "events.json")
POLLS_FILE = os.path.join(DATA_DIR, "polls.json")
RUN_LOGS_FILE = os.path.join(DATA_DIR, "run_logs.json")

EVENT_TYPES = [
    "Treino Semanal",
    "Treino Longo",
    "Prova / Competição",
    "Convívio",
]

EVENT_STATUSES = [
    "Confirmado",
    "Alterado",
    "Cancelado",
]

PACE_OPTIONS = [
    "Todos os ritmos",
    "Iniciante / Caminhada",
    "Ritmo confortável (Z2)",
    "6:00+ /km",
    "5:30 - 6:00 /km",
    "5:00 - 5:30 /km",
    "< 5:00 /km",
    "Ritmo de Prova",
]

EVENT_DEFAULTS = {
    "id": "",
    "title": "Treino",
    "type": "Treino Semanal",
    "status": "Confirmado",
    "date": "",
    "time": "19:30",
    "location": "",
    "maps_url": "",
    "route_url": "",
    "distance": "",
    "pace": "Todos os ritmos",
    "leader": "",
    "max_participants": 0,
    "participants": [],
    "coffee_spot": "",
    "photos_url": "",
    "description": "",
    "created_at": "",
    "updated_at": "",
}


def now_timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure_data_dir():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR, exist_ok=True)


def _atomic_write_json(filepath: str, data):
    """Escrita atómica via ficheiro temporário + fsync + os.replace."""
    ensure_data_dir()
    fd, tmp_path = tempfile.mkstemp(dir=DATA_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, filepath)
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise


def _normalize_participant(p) -> dict | None:
    if isinstance(p, str):
        clean_name = p.strip()
        if not clean_name:
            return None
        return {"name": clean_name, "pace": "", "confirmed_at": ""}
    if isinstance(p, dict):
        clean_name = str(p.get("name", "")).strip()
        if not clean_name:
            return None
        return {
            "name": clean_name,
            "pace": str(p.get("pace", "")).strip(),
            "confirmed_at": str(p.get("confirmed_at", "")).strip(),
        }
    return None


def normalize_event(ev: dict) -> dict:
    """Garante retrocompatibilidade com eventos antigos no JSON."""
    normalized = dict(EVENT_DEFAULTS)
    normalized.update(ev or {})

    if not normalized.get("id"):
        normalized["id"] = str(uuid.uuid4())[:8]

    if normalized.get("status") not in EVENT_STATUSES:
        normalized["status"] = "Confirmado"

    raw_participants = normalized.get("participants")
    if isinstance(raw_participants, list):
        clean_list = []
        for item in raw_participants:
            norm_p = _normalize_participant(item)
            if norm_p:
                clean_list.append(norm_p)
        normalized["participants"] = clean_list
    else:
        normalized["participants"] = []

    try:
        normalized["max_participants"] = max(0, int(normalized.get("max_participants") or 0))
    except (ValueError, TypeError):
        normalized["max_participants"] = 0

    ts = now_timestamp()
    if not normalized.get("created_at"):
        normalized["created_at"] = ts
    if not normalized.get("updated_at"):
        normalized["updated_at"] = normalized["created_at"]

    return normalized


def load_events() -> list[dict]:
    ensure_data_dir()
    if not os.path.exists(EVENTS_FILE):
        ts = now_timestamp()
        initial_events = [
            {
                "id": "1",
                "title": "Treino Noturno de Terça",
                "type": "Treino Semanal",
                "status": "Confirmado",
                "date": "2026-09-22",
                "time": "19:00",
                "location": "Rossio - Aveiro",
                "maps_url": "",
                "route_url": "",
                "distance": "8 km",
                "pace": "Todos os ritmos",
                "leader": "",
                "max_participants": 0,
                "participants": [],
                "description": "Treino normal em local especial.",
                "created_at": ts,
                "updated_at": ts,
            },
            {
                "id": "2",
                "title": "Piquenique de Sábado",
                "type": "Convívio",
                "status": "Confirmado",
                "date": "2026-09-26",
                "time": "12:30",
                "location": "Marginal Fluvial",
                "maps_url": "",
                "route_url": "",
                "distance": "16 km",
                "pace": "Ritmo confortável (Z2)",
                "leader": "",
                "max_participants": 0,
                "participants": [],
                "description": "Piquenique com a família e amigos, com direito a passeio de barco.",
                "created_at": ts,
                "updated_at": ts,
            },
        ]
        save_events(initial_events)
        return [normalize_event(e) for e in initial_events]
    try:
        with open(EVENTS_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
            if isinstance(raw, list):
                return [normalize_event(e) for e in raw]
            return []
    except Exception:
        return []


def save_events(events: list[dict]):
    normalized = [normalize_event(e) for e in events]
    _atomic_write_json(EVENTS_FILE, normalized)


def upsert_event(event_data: dict) -> dict:
    """Cria ou atualiza um evento preservando participantes e created_at."""
    events = load_events()
    ts = now_timestamp()
    target_id = event_data.get("id")

    existing = next((e for e in events if e["id"] == target_id), None) if target_id else None
    if existing:
        merged = dict(existing)
        merged.update(event_data)
        merged["created_at"] = existing.get("created_at") or ts
        merged["updated_at"] = ts
        if "participants" not in event_data:
            merged["participants"] = existing.get("participants", [])
        saved_item = normalize_event(merged)
        events = [saved_item if e["id"] == target_id else e for e in events]
    else:
        new_item = dict(event_data)
        new_item["id"] = target_id or str(uuid.uuid4())[:8]
        new_item["created_at"] = ts
        new_item["updated_at"] = ts
        saved_item = normalize_event(new_item)
        events.append(saved_item)

    save_events(events)
    return saved_item


def delete_event(event_id: str) -> bool:
    events = load_events()
    filtered = [e for e in events if e["id"] != event_id]
    if len(filtered) == len(events):
        return False
    save_events(filtered)
    return True


def add_participant(event_id: str, name: str, pace: str = "") -> tuple[bool, str]:
    """Regista presença (RSVP) de um atleta num treino."""
    clean_name = name.strip()
    if not clean_name:
        return False, "Por favor, indique o seu nome."

    events = load_events()
    target = next((e for e in events if e["id"] == event_id), None)
    if not target:
        return False, "Evento não encontrado."

    if target.get("status") == "Cancelado":
        return False, "Este evento encontra-se cancelado."

    participants = target.get("participants", [])
    if any(p["name"].lower() == clean_name.lower() for p in participants):
        return False, f"'{clean_name}' já está confirmado neste evento."

    max_p = target.get("max_participants", 0)
    if max_p > 0 and len(participants) >= max_p:
        return False, "As vagas para este evento já estão esgotadas."

    participants.append(
        {
            "name": clean_name,
            "pace": pace.strip(),
            "confirmed_at": now_timestamp(),
        }
    )
    target["participants"] = participants
    target["updated_at"] = now_timestamp()
    save_events(events)
    return True, f"Presença confirmada, {clean_name}! Bons treinos! 🏃"


def remove_participant(event_id: str, name: str) -> bool:
    clean_name = name.strip().lower()
    events = load_events()
    target = next((e for e in events if e["id"] == event_id), None)
    if not target:
        return False

    before = len(target.get("participants", []))
    target["participants"] = [
        p for p in target.get("participants", []) if p["name"].lower() != clean_name
    ]
    if len(target["participants"]) == before:
        return False

    target["updated_at"] = now_timestamp()
    save_events(events)
    return True


def load_polls() -> list[dict]:
    ensure_data_dir()
    if not os.path.exists(POLLS_FILE):
        initial_polls = [
            {
                "id": "1",
                "question": "Qual o melhor dia para o Treino Longo desta semana?",
                "options": [
                    {"text": "Sábado às 08:30", "votes": 4},
                    {"text": "Domingo às 09:00", "votes": 7},
                    {"text": "Domingo às 08:00", "votes": 2},
                ],
                "active": True,
                "created_at": "2026-09-21",
            }
        ]
        save_polls(initial_polls)
        return initial_polls
    try:
        with open(POLLS_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
            return raw if isinstance(raw, list) else []
    except Exception:
        return []


def save_polls(polls: list[dict]):
    _atomic_write_json(POLLS_FILE, polls)


def load_run_logs() -> list[dict]:
    ensure_data_dir()
    if not os.path.exists(RUN_LOGS_FILE):
        save_run_logs([])
        return []
    try:
        with open(RUN_LOGS_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
            return raw if isinstance(raw, list) else []
    except Exception:
        return []


def save_run_logs(logs: list[dict]):
    _atomic_write_json(RUN_LOGS_FILE, logs)


def add_run_log(
    athlete_name: str,
    run_date: str,
    distance_km: float,
    pace: str = "",
    feeling: str = "Bom",
    notes: str = "",
) -> tuple[bool, str]:
    clean_name = athlete_name.strip()
    if not clean_name:
        return False, "Por favor, indique o seu nome."
    if distance_km <= 0:
        return False, "A distância deve ser maior que 0 km."

    logs = load_run_logs()
    logs.append(
        {
            "id": str(uuid.uuid4())[:8],
            "athlete": clean_name,
            "date": run_date,
            "distance_km": round(float(distance_km), 2),
            "pace": pace.strip(),
            "feeling": feeling,
            "notes": notes.strip(),
            "created_at": now_timestamp(),
        }
    )
    save_run_logs(logs)
    return True, f"Treino de {distance_km:.1f} km registado para {clean_name}! 🏅"
