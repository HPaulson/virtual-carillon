"""Select bundled hymns using the celebration chosen by the HA calendar."""
from __future__ import annotations

import hashlib
import random
import re

FEAST_KEYS = {
    "MaryMotherOfGod": "mary-mother-of-god", "Epiphany": "epiphany-of-the-lord",
    "BaptismLord": "baptism-of-the-lord", "Presentation": "purification-of-the-lord",
    "OurLadyOfLourdes": "our-lady-of-lourdes", "Annunciation": "annunciation",
    "Ascension": "ascension-of-the-lord", "Pentecost": "pentecost",
    "Trinity": "trinity-sunday", "CorpusChristi": "corpus-christi",
    "SacredHeart": "sacred-heart-of-jesus", "Assumption": "assumption-of-mary",
    "NativityVirginMary": "nativity-of-mary", "QueenshipMary": "queenship-of-mary",
    "OurLadyOfSorrows": "our-lady-of-sorrows", "ImmaculateConception": "immaculate-conception",
    "ExaltationCross": "exaltation-of-the-holy-cross", "AllSaints": "all-saints",
    "AllSouls": "all-souls", "ChristKing": "christ-the-king",
}
KEYWORDS = {
    "marian": ("our lady", "virgin mary", "blessed virgin", "mary", "theotokos"),
    "eucharistic": ("corpus christi", "holy thursday"),
    "holy-spirit": ("holy spirit", "pentecost"),
    "passion": ("holy thursday", "good friday", "passion", "cross"),
    "resurrection": ("resurrection", "easter"),
    "christological": ("corpus christi", "sacred heart", "trinity", "ascension", "resurrection", "easter", "cross", "epiphany", "nativity of the lord", "christmas"),
    "angels": ("angel",), "apostles": ("apostle",), "martyrs": ("martyr",),
    "virgins": ("virgin",), "doctors": ("doctor",),
    "religious": ("religious", "abbot", "monk", " nun"),
    "pastors": ("pastor", "bishop", "pope"), "missionaries": ("missionar",),
    "educators": ("educator",), "works-of-mercy": ("works of mercy",),
    "holy-women": ("holy women",),
}
FEAST_NAMES = {
    "annunciation": "annunciation", "assumption": "assumption-of-mary",
    "nativity of mary": "nativity-of-mary", "immaculate conception": "immaculate-conception",
    "mother of god": "mary-mother-of-god", "visitation": "visitation",
    "queenship of mary": "queenship-of-mary", "corpus christi": "corpus-christi",
    "holy thursday": "holy-thursday", "sacred heart": "sacred-heart-of-jesus",
    "pentecost": "pentecost", "trinity": "trinity-sunday",
    "ascension": "ascension-of-the-lord", "epiphany": "epiphany-of-the-lord",
    "nativity of the lord": "nativity-of-the-lord", "all saints": "all-saints",
    "all souls": "all-souls", "dedication": "dedication-of-a-church",
}
HOUR_THEMES = {"matins": "contemplative", "lauds": "praise", "daytime": "passion",
               "vespers": "thanksgiving", "compline": "confidence"}


def normal(value: str) -> str:
    return " ".join(re.sub(r"[·'’_\-]", " ", str(value).lower()).split())


def stable(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"([a-z])([A-Z])", r"\1-\2", value).lower()).strip("-")


def season(value: str) -> str:
    text = normal(value or "")
    for word, result in (("advent", "advent"), ("christmas", "christmas"),
                         ("epiphany", "epiphany"), ("lent", "lent"),
                         ("holy week", "holy-week"), ("easter", "easter"),
                         ("ordinary", "ordinary-time")):
        if word in text:
            return result
    return "general"


def event_tags(event: dict) -> dict:
    key = str(event.get("event_key") or "")
    text = normal(" ".join([key, str(event.get("name") or ""),
                            str(event.get("grade_label") or ""), *map(str, event.get("common") or [])]))
    categories = {category for category, words in KEYWORDS.items() if any(word in text for word in words)}
    feasts = {value for word, value in FEAST_NAMES.items() if word in text}
    if key in FEAST_KEYS:
        feasts.add(FEAST_KEYS[key])
    saints = set()
    if re.search(r"(^| )(saint|saints|st |sts |san |santa |santo |sanct|beat|blessed )", text):
        saints.add(stable(key or str(event.get("name") or "")))
        categories.add("saints")
    return {"feasts": feasts, "saints": saints, "categories": categories or {"general"},
            "seasons": {season(event.get("season", ""))}}


def _set(values) -> set[str]:
    return {normal(value) for value in (values or [])}


def select(catalog: dict, day: dict | None, options: dict, played=()) -> str | None:
    hymns = [a for a in catalog["assets"] if a["type"] == "hymn"]
    fixed = options.get("fixed_asset_id")
    if fixed:
        return next((a["id"] for a in hymns if a["id"] == fixed), None)
    explicit_feasts = _set(options.get("feast_ids"))
    explicit_categories = _set(options.get("category_ids"))
    explicit_seasons = _set(options.get("seasons"))
    events = [day, *(day.get("other_events") or [])] if day else []
    tags = [event_tags(event) for event in events]
    if not events and not explicit_categories:
        return None
    # Conditions may match any celebration, while scoring follows HA's primary event.
    if options.get("feast_ids") and not any(explicit_feasts & _set(t["feasts"]) for t in tags):
        return None
    if explicit_seasons and not any(explicit_seasons & _set(t["seasons"]) for t in tags):
        return None
    ranks = ["feria", "commemoration", "optional memorial", "memorial", "feast",
             "feast of the lord", "solemnity", "higher solemnity"]
    if options.get("rank") and not any(
        normal(str(e.get("grade_label", ""))) == normal(options["rank"]) or
        (isinstance(e.get("grade"), int) and 0 <= e["grade"] < len(ranks)
         and ranks[e["grade"]] == normal(options["rank"])) for e in events
    ):
        return None
    primary = tags[0] if tags else {"feasts": set(), "saints": set(), "categories": set(), "seasons": set()}
    automatic = not (explicit_feasts or explicit_categories or explicit_seasons)
    targets = {
        "feasts": explicit_feasts or (_set(primary["feasts"]) if automatic else set()),
        "saints": _set(primary["saints"]) if automatic else set(),
        "categories": explicit_categories or (_set(primary["categories"]) - {"general"} if automatic else set()),
        "seasons": explicit_seasons or _set(primary["seasons"]),
    }
    hours = _set(options.get("canonical_hours") or options.get("offices"))
    played = set(played)
    scored = []
    for hymn in hymns:
        ht = hymn.get("liturgicalTags") or {}
        fields = {field: _set(ht.get(field)) for field in ("feasts", "saints", "categories", "seasons", "canonicalHours", "offices")}
        if options.get("offices") and not fields["offices"] & _set(options["offices"]):
            continue
        score = sum(len(fields[field] & targets[field]) * weight for field, weight in
                    (("feasts", 100), ("saints", 80), ("categories", 45), ("seasons", 35)))
        score += len(fields["canonicalHours"] & hours) * 55 + len(fields["offices"] & hours) * 25
        themes = {HOUR_THEMES[h] for h in hours if h in HOUR_THEMES}
        score += len(fields["categories"] & themes) * 50
        if targets["seasons"] and fields["seasons"] and "general" not in fields["seasons"] and not fields["seasons"] & targets["seasons"]:
            score -= 45
        if not automatic:
            tier = next((i for i, field in enumerate(("feasts", "saints", "categories", "seasons"))
                         if fields[field] & targets[field]), 4)
            if tier == 4 and "general" not in fields["seasons"] and "general" not in fields["categories"]:
                continue
            score = -tier * 1000 + (1 if fields["canonicalHours"] & hours else 0)
        scored.append((score, hymn["id"]))
    if not scored:
        return None
    unused = [(score, key) for score, key in scored if key not in played]
    pool = unused if unused and (not automatic or max(s for s, _ in unused) > 0) else scored
    best = max(score for score, _ in pool)
    tied = sorted(key for score, key in pool if score == best)
    if options.get("strategy") == "sequential":
        return tied[0]
    seed = options.get("seed")
    return random.Random(str(seed)).choice(tied) if seed is not None else random.choice(tied)
