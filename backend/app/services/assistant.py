"""TRANSITIQ travel assistant.

A rule-based assistant that parses a request, calls the real journey planner,
and explains the result. An optional LLM (OpenAI-compatible API, key kept on the
backend) can rephrase the reply, but it is always given only the structured
route data and is instructed never to invent schedules, fares or availability.
When no LLM key is configured, the rule-based reply is returned.
"""
from __future__ import annotations

import json
import logging

import httpx
from sqlalchemy.orm import Session

from ..config import settings
from ..data.karnataka import ASSISTANT_PHRASES
from ..models import Stop
from .network import get_network
from .routing import plan_journey

logger = logging.getLogger("transitiq.assistant")

MODE_NAMES = {"bus": "bus", "city_bus": "city bus", "metro": "metro", "train": "train", "walking": "walk"}

KEYWORDS = {
    "cheap": ["cheap", "cheapest", "low fare", "budget", "low cost", "ಕಡಿಮೆ ದರ", "ಅಗ್ಗ", "सस्ता", "सस्ते", "कम पैसा", "மலிவு", "చౌక", "വില കുറഞ്ഞ", "स्वस्त", "সস্তা", "سستا", "સસ્તું", "ਸਸਤਾ", "ଶସ୍ତା", "সস্তীয়া"],
    "walking": ["less walk", "minimum walk", "min walking", "least walk", "walking", "walk", "ನಡಿಗೆ", "ನಡೆಯ", "पैदल", "चलने", "குறைந்த நடை", "నడక", "നടത്ത", "चालण", "হাঁটা", "چلنے", "ચાલવા", "ਤੁਰਨ", "ଚାଲିବା", "খোজ"],
    "accessible": ["wheelchair", "step-free", "step free", "accessible", "accessibility", "ಗಾಲಿಕುರ್ಚಿ", "ಪ್ರವೇಶ", "ವ್ಹೀಲ್‌ಚೇರ್", "व्हीलचेयर", "सुलभ", "சக்கர நாற்காலி", "వీల్‌చెయిర్", "വീൽചെയർ", "व्हीलचेअर", "হুইলচেয়ার", "ویل چیئر", "વ્હીલચેર", "ਵ੍ਹੀਲਚੇਅਰ", "ହୁଇଲଚେୟାର", "হুইলচেয়াৰ"],
    "fastest": ["fastest", "fast", "quickest", "quick", "ಬೇಗ", "ವೇಗ", "जल्दी", "तेज", "விரைவு", "வேகமாக", "వేగంగా", "വേഗം", "जलद", "দ্রুত", "تیز", "ઝડપી", "ਤੇਜ਼", "ଶୀଘ୍ର", "দ্ৰুত"],
    "transfers": ["fewer transfers", "less transfers", "no transfer", "transfers", "ಬದಲಾವಣೆ", "बदल", "மாற்றம்", "ట్రాన్స్ఫర్", "മാറ്റം", "बदल", "বদল", "تبدیلی", "બદલી", "ਬਦਲਾਅ", "ବଦଳ", "সলনি"],
    "delay": ["delay", "delayed", "late", "running late", "ವಿಳಂಬ", "देरी", "தாமதம்", "ఆలస్యం", "കാലതാമസം", "विलंब", "বিলম্ব", "تاخیر", "વિલંબ", "ਦੇਰੀ", "ବିଳମ୍ବ", "পলম"],
    "help": ["help", "what can you do", "how do i", "how to use", "ಸಹಾಯ", "मदद", "உதவி", "సహాయం", "സഹായം", "मदत", "সাহায্য", "مدد", "મદદ", "ਮਦਦ", "ସହାୟ", "সহায়"],
    "greet": ["hello", " hi ", "hi ", "namaste", "ನಮಸ್ಕಾರ", "नमस्ते", "வணக்கம்", "నమస్కారం", "നമസ്കാരം", "নমস্কার", "ہیلو", "નમસ્તે", "ਸਤ ਸ੍ਰੀ", "ନମସ୍କାର", "নমস্কাৰ"],
}

SUPPORTED_LANGS = set(ASSISTANT_PHRASES.keys())


def _detect(text: str, key: str) -> bool:
    low = " " + text.lower() + " "
    for kw in KEYWORDS[key]:
        if kw in low:
            return True
    return False


def find_places(db: Session, text: str) -> list[dict]:
    t = text.lower()
    candidates = []
    for s in db.query(Stop).all():
        try:
            aliases = json.loads(s.aliases or "[]")
        except ValueError:
            aliases = []
        names = [s.name] + [str(a) for a in aliases]
        if "(" in s.name:
            names.append(s.name.split("(")[0].strip())
        for n in names:
            nl = n.strip().lower()
            if len(nl) < 3:
                continue
            idx = t.find(nl)
            if idx >= 0:
                candidates.append((idx, len(nl), s))
    candidates.sort(key=lambda x: (x[0], -x[1]))
    occupied: list[tuple[int, int]] = []
    chosen = []
    for idx, ln, s in candidates:
        end = idx + ln
        if any(not (end <= a or idx >= b) for a, b in occupied):
            continue
        occupied.append((idx, end))
        chosen.append((idx, end, s))
    chosen.sort(key=lambda x: x[0])
    out = []
    seen = set()
    for idx, end, s in chosen:
        if s.id in seen:
            continue
        seen.add(s.id)
        out.append({
            "id": s.id, "name": s.name, "city": s.city, "district": s.district,
            "lat": s.lat, "lon": s.lon, "_start": idx, "_end": end,
        })
    return out


FROM_MARKERS = [
    "ನಿಂದ", "ಇಂದ", " from ", "से ", "இருந்து", "నుండి", "മുതൽ", "पासून", "থেকে",
    " سے ", "થી", "ਤੋਂ", "ରୁ ", "পৰা",
]


def _clean_place(place: dict | None) -> dict | None:
    if not place:
        return None
    return {k: v for k, v in place.items() if not k.startswith("_")}


def _pick_direction(text: str, places: list[dict]):
    """Pick source/destination using 'from' markers, falling back to text order."""
    low = text.lower()
    from_idx = -1
    for marker in FROM_MARKERS:
        i = low.find(marker)
        if i >= 0 and (from_idx < 0 or i < from_idx):
            from_idx = i
    if from_idx > 0 and len(places) >= 2:
        before = [p for p in places if p.get("_end", -1) >= 0 and p["_end"] <= from_idx]
        after = [p for p in places if p.get("_start", -1) > from_idx]
        if before and after:
            return before[-1], after[0]
    return places[0], places[1]


def _summary(route: dict) -> str:
    m = route["metrics"]
    rides = [leg for leg in route["legs"] if leg["type"] == "ride"]
    if not rides:
        return f"Walk about {m['walking_m']} m. Total {m['duration_min']} min."
    parts = []
    for leg in rides:
        parts.append(
            f"{MODE_NAMES.get(leg['mode'], leg['mode'])} ({leg['route_name']}) from {leg['from_stop']['name']} to {leg['to_stop']['name']}"
        )
    return (f"{'; then '.join(parts)}. Total {m['duration_min']} min, estimated fare ₹{m['fare']}, "
            f"{m['transfers']} transfer(s), {m['walking_m']} m walking.")


async def _llm_rephrase(message: str, language: str, reply: str, plan: dict | None) -> str | None:
    if not settings.LLM_API_KEY:
        return None
    summary_data = {"reply_draft": reply, "routes": []}
    if plan:
        for r in plan.get("routes", [])[:3]:
            summary_data["routes"].append({
                "badges": r.get("badges", []),
                "metrics": r.get("metrics"),
                "legs": [
                    {"mode": l.get("mode"), "route": l.get("route_name"), "from": (l.get("from_stop") or {}).get("name"),
                     "to": (l.get("to_stop") or {}).get("name")}
                    for l in r.get("legs", []) if l["type"] == "ride"
                ],
                "accessibility": r.get("accessibility", {}).get("label"),
                "data_source": r.get("data_source"),
            })
        if plan.get("message"):
            summary_data["message"] = plan["message"]
    system = (
        "You are the TRANSITIQ public transport assistant for Karnataka, India. "
        "Reply in the language with ISO code: " + language + ". "
        "Use ONLY the structured data given by the user message. Never invent bus numbers, train numbers, "
        "schedules, fares, live vehicle positions, delays or accessibility facilities. "
        "Say clearly that the route data is demo sample data when it is. Keep the answer short (2-4 sentences)."
    )
    payload = {
        "model": settings.LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps({"message": message, "data": summary_data}, ensure_ascii=False)},
        ],
        "temperature": 0.2,
        "max_tokens": 300,
    }
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(
                settings.LLM_BASE_URL + "/chat/completions",
                headers={"Authorization": f"Bearer {settings.LLM_API_KEY}", "Content-Type": "application/json"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
        content = data["choices"][0]["message"]["content"].strip()
        return content or None
    except Exception as exc:
        logger.warning("LLM rewrite failed, using rule-based reply: %s", exc)
        return None


async def assistant_reply(db: Session, message: str, language: str = "en", context: dict | None = None) -> dict:
    lang = language if language in SUPPORTED_LANGS else "en"
    phrases = ASSISTANT_PHRASES[lang]
    english = ASSISTANT_PHRASES["en"]
    text = (message or "").strip()
    ctx = context or {}
    src_ctx = ctx.get("source") if isinstance(ctx.get("source"), dict) else None
    dst_ctx = ctx.get("destination") if isinstance(ctx.get("destination"), dict) else None

    suggestions = [
        "Find a route from Bengaluru to Mysuru",
        "Cheapest route from Mysuru to Mangaluru",
        "Step-free route from Bengaluru to Whitefield",
    ]
    base = {
        "language": lang, "provider": "rule_based", "intent": "help",
        "context": {"source": src_ctx, "destination": dst_ctx},
        "routes": [], "plan": None, "suggestions": suggestions,
    }

    if not text:
        base["reply"] = phrases["help"]
        return base

    # Greet only when message is basically a greeting
    stripped = text.lower().strip(" !.,?")
    is_greet = stripped in {"hi", "hello", "hey", "namaste", "namaskara", "vanakkam"} or any(
        stripped == kw.strip() for kw in KEYWORDS["greet"]
    )
    if is_greet:
        base["intent"] = "greet"
        base["reply"] = phrases["greet"]
        return base

    wants = {
        "cheap": _detect(text, "cheap"),
        "walking": _detect(text, "walking"),
        "accessible": _detect(text, "accessible"),
        "fastest": _detect(text, "fastest"),
        "transfers": _detect(text, "transfers"),
    }

    if _detect(text, "delay") and not any(k in text.lower() for k in (" from ", " to ")):
        base["intent"] = "delay"
        base["reply"] = phrases["delay"]
        return base

    places = find_places(db, text)
    source = _clean_place(src_ctx)
    destination = _clean_place(dst_ctx)
    if len(places) >= 2:
        p_src, p_dst = _pick_direction(text, places)
        source, destination = _clean_place(p_src), _clean_place(p_dst)
    elif len(places) == 1:
        place = _clean_place(places[0])
        if source is None and destination is None:
            source = place
            destination = None
        elif source is not None and destination is None:
            if place.get("id") == source.get("id"):
                destination = None
            else:
                destination = place
        elif destination is not None and source is None:
            if place.get("id") == destination.get("id"):
                source = None
            else:
                source = place
        else:
            # Both already known: restart with the new place as source
            source, destination = place, None

    base["context"] = {"source": source, "destination": destination}

    if source and not destination:
        base["intent"] = "ask_dest"
        base["reply"] = phrases["ask_dest"]
        return base
    if destination and not source:
        base["intent"] = "ask_src"
        base["reply"] = phrases["ask_src"]
        return base
    if not source and not destination:
        base["intent"] = "help"
        base["reply"] = phrases["help"]
        return base

    if _detect(text, "help") and not places:
        base["intent"] = "help"
        base["reply"] = phrases["help"]
        return base

    prefs = {
        "modes": ["bus", "city_bus", "metro", "train"],
        "budget": None,
        "max_walking_m": 1000 if wants["walking"] else 3000,
        "max_transfers": 2 if wants["transfers"] else 3,
        "step_free": bool(wants["accessible"]),
        "wheelchair": bool(wants["accessible"]),
        "avoid_stairs": bool(wants["accessible"]),
        "require_verified_accessible": False,
    }
    net = get_network(db)
    plan = plan_journey(net, source, destination, None, prefs)
    routes = plan.get("routes", [])
    if routes:
        if wants["cheap"]:
            routes.sort(key=lambda r: (r["metrics"]["fare"], r["scores"]["balanced"]))
        elif wants["walking"]:
            routes.sort(key=lambda r: (r["metrics"]["walking_m"], r["scores"]["balanced"]))
        elif wants["fastest"]:
            routes.sort(key=lambda r: (r["metrics"]["duration_min"], r["scores"]["balanced"]))
        elif wants["transfers"]:
            routes.sort(key=lambda r: (r["metrics"]["transfers"], r["scores"]["balanced"]))
        elif wants["accessible"]:
            order = {"verified_accessible": 0, "unknown": 1, "user_reported": 2, "verified_inaccessible": 3}
            routes.sort(key=lambda r: (order.get(r["accessibility"]["status"], 9), r["metrics"]["duration_min"]))

    base["intent"] = "plan"
    base["plan"] = plan
    if routes:
        top = routes[:3]
        base["routes"] = top
        summary = _summary(top[0])
        reply = phrases["found"].format(n=len(routes), src=source["name"], dst=destination["name"])
        reply += " " + phrases["explain"].format(src=source["name"], dst=destination["name"], summary=summary)
        if wants["accessible"]:
            reply += " " + top[0]["accessibility"]["label"] + "."
        base["reply"] = reply
    else:
        reason = plan.get("message") or "No route is available in the dataset."
        base["reply"] = phrases["none"].format(src=source["name"], dst=destination["name"], reason=reason)

    llm_text = await _llm_rephrase(text, lang, base["reply"], plan)
    if llm_text:
        base["reply"] = llm_text
        base["provider"] = "llm"
    return base
