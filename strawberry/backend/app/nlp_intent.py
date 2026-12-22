import re
from typing import List, Optional, Tuple
from .schemas import ParsedIntent


STOPWORDS = {
    "i", "me", "my", "need", "want", "looking", "for", "a", "an", "the", "some",
    "best", "good", "top", "cheap", "affordable", "under", "below", "less", "than",
    "above", "over", "between", "and", "to", "around", "near", "max", "budget",
    "rs", "inr", "rupees", "price", "with", "in", "on", "of", "items", "products",
    "things", "stuff", "something", "buy", "get", "find", "show", "recommend",
}

OCCASION_SYNONYMS = {
    "college": ["college", "campus", "university", "student", "dorm", "hostel", "study", "lecture", "exam", "semester", "school"],
    "gaming": ["gaming", "gamer", "esports", "fps", "valorant", "bgmi", "pc gaming", "console", "rgb", "stream", "streaming"],
    "office": ["office", "work", "wfh", "remote", "desk", "corporate", "meeting", "productivity", "coding", "programming"],
    "travel": ["travel", "trip", "commute", "flight", "vacation", "backpack", "portable", "outdoor", "luggage"],
    "fitness": ["fitness", "gym", "workout", "yoga", "running", "exercise", "health", "training", "sports"],
    "home": ["home", "room", "bedroom", "living", "kitchen", "decor", "ambient", "setup"],
    "gift": ["gift", "present", "birthday", "anniversary", "friend", "brother", "sister"],
    "creator": ["creator", "youtube", "podcast", "vlog", "video", "camera", "content", "recording"],
    "everyday": ["everyday", "daily", "edc", "regular", "casual"],
}

CATEGORY_SYNONYMS = {
    "Smartphones & Tech": ["phone", "smartphone", "mobile", "android", "iphone", "5g", "charger", "powerbank", "power bank", "magsafe", "usb-c", "adapter"],
    "Gaming & Esports": ["gaming", "keyboard", "mouse", "headset", "controller", "gamepad", "mousepad", "esports", "rgb"],
    "College & Study": ["college", "study", "backpack", "bag", "lamp", "notebook", "calculator", "stationery", "flask", "bottle", "essentials"],
    "Audio & Music": ["audio", "music", "earbuds", "tws", "headphones", "speaker", "anc", "bluetooth", "sound"],
    "Fitness & Wellness": ["fitness", "smartwatch", "watch", "yoga", "mat", "resistance", "massage", "gym", "workout"],
    "Work & Productivity": ["work", "laptop", "stand", "riser", "hub", "hdmi", "ssd", "storage", "monitor", "ergonomic", "productivity"],
    "Home & Smart Living": ["home", "bulb", "light", "led", "coffee", "frother", "organizer", "cable", "smart home"],
    "Travel & Everyday Carry": ["travel", "pouch", "sling", "tracker", "airtag", "edc", "carry"],
}


def _parse_number(num_str: str, suffix: Optional[str] = None) -> float:
    cleaned = num_str.replace(",", "").strip()
    val = float(cleaned)
    if suffix and suffix.lower() == "k":
        val *= 1000.0
    return val


def extract_budget(query: str) -> Tuple[Optional[float], Optional[float]]:
    q = query.lower()
    min_budget = None
    max_budget = None

    # Pattern 1: "between 500 and 1500" or "500 - 1500" or "₹500 to ₹2,000"
    between_match = re.search(
        r"(?:between|from)?\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?\s*(?:and|to|-)\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?",
        q,
    )
    if between_match:
        v1 = _parse_number(between_match.group(1), between_match.group(2))
        v2 = _parse_number(between_match.group(3), between_match.group(4))
        return min(v1, v2), max(v1, v2)

    # Pattern 2: "under / below / less than / max / within ₹1,500" or "under 2k"
    under_match = re.search(
        r"(?:under|below|less than|max|maximum|within|upto|up to|<)\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?",
        q,
    )
    if under_match:
        max_budget = _parse_number(under_match.group(1), under_match.group(2))

    # Pattern 3: "above / over / min ₹1000"
    over_match = re.search(
        r"(?:above|over|more than|min|minimum|at least|>)\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?",
        q,
    )
    if over_match:
        min_budget = _parse_number(over_match.group(1), over_match.group(2))

    # Pattern 4: "around ₹2000" -> +/- 25%
    if max_budget is None and min_budget is None:
        around_match = re.search(
            r"(?:around|approx|approximately|~)\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?",
            q,
        )
        if around_match:
            target = _parse_number(around_match.group(1), around_match.group(2))
            min_budget = round(target * 0.65, 0)
            max_budget = round(target * 1.25, 0)

    # Pattern 5: bare currency e.g. "₹1500" or "rs 1500"
    if max_budget is None and min_budget is None:
        bare_match = re.search(r"(?:₹|rs\.?|inr)\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?", q)
        if bare_match:
            max_budget = _parse_number(bare_match.group(1), bare_match.group(2))

    return min_budget, max_budget


def extract_intent(query: str) -> ParsedIntent:
    q_lower = query.lower().strip()
    min_budget, max_budget = extract_budget(q_lower)

    detected_occasions: List[str] = []
    for occasion, synonyms in OCCASION_SYNONYMS.items():
        if any(re.search(rf"\b{re.escape(syn)}\b", q_lower) for syn in synonyms):
            detected_occasions.append(occasion)

    detected_categories: List[str] = []
    for cat, synonyms in CATEGORY_SYNONYMS.items():
        if any(re.search(rf"\b{re.escape(syn)}\b", q_lower) for syn in synonyms):
            detected_categories.append(cat)

    # Clean query for keywords (remove currency symbols & budget numbers)
    cleaned = re.sub(r"(?:₹|rs\.?|inr)\s*\d[\d,]*(?:\.\d+)?\s*k?", " ", q_lower)
    cleaned = re.sub(r"\b\d[\d,]*k?\b", " ", cleaned)
    tokens = re.findall(r"[a-z0-9\-]+", cleaned)
    keywords = [t for t in tokens if t not in STOPWORDS and len(t) > 1]

    # Build human-readable summary
    parts = []
    if detected_categories:
        parts.append(f"Categories: {', '.join(detected_categories[:2])}")
    if detected_occasions:
        parts.append(f"Occasion: {', '.join(detected_occasions[:2])}")
    if max_budget is not None and min_budget is not None:
        parts.append(f"Budget: ₹{int(min_budget):,} – ₹{int(max_budget):,}")
    elif max_budget is not None:
        parts.append(f"Under ₹{int(max_budget):,}")
    elif min_budget is not None:
        parts.append(f"Above ₹{int(min_budget):,}")
    if keywords and not parts:
        parts.append(f"Keywords: {', '.join(keywords[:4])}")

    intent_summary = " • ".join(parts) if parts else f"Semantic match for \"{query.strip()}\""

    return ParsedIntent(
        raw_query=query.strip(),
        min_budget=min_budget,
        max_budget=max_budget,
        detected_occasions=detected_occasions,
        detected_categories=detected_categories,
        keywords=keywords,
        intent_summary=intent_summary,
    )
