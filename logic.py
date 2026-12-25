import json
from datetime import date, datetime
from pathlib import Path

DATA_PATH = Path(__file__).parent / "data" / "programs.json"


def load_programs():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_deadline(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def days_left(program, today=None):
    today = today or date.today()
    return (parse_deadline(program["deadline"]) - today).days


def is_eligible(profile, program, today=None):
    today = today or date.today()

    if parse_deadline(program["deadline"]) < today:
        return False
    if profile["course"] not in program["eligible_courses"]:
        return False
    if profile["stage"] not in program["eligible_stages"]:
        return False
    return True


def score_program(profile, program, today=None):
    score = 0
    reasons = []

    if profile["stage"] in program["eligible_stages"]:
        score += 3
        reasons.append(f"соответствует стадии «{profile['stage']}»")

    common_interests = sorted(set(profile["interests"]) & set(program["interests"]))
    if common_interests:
        score += 2 * len(common_interests)
        reasons.append("совпадают интересы: " + ", ".join(common_interests))

    if profile["goal"] in program["goal_tags"]:
        score += 2
        reasons.append(f"соответствует цели «{profile['goal']}»")

    d = days_left(program, today)
    if d <= 14:
        score += 2
        reasons.append(f"дедлайн через {d} дн. — скоро")
    elif d <= 30:
        score += 1
        reasons.append(f"дедлайн через {d} дн.")

    return score, reasons


def explain_match(profile, program, reasons, today=None):
    d = days_left(program, today)
    if reasons:
        text = "; ".join(reasons)
        text = text[0].upper() + text[1:]
    else:
        text = "Соответствует базовым условиям участия"
    return f"{text}. Дедлайн: {program['deadline']} (через {d} дн.)."


def recommend_programs(profile, programs, today=None):
    today = today or date.today()
    candidates = [p for p in programs if is_eligible(profile, p, today)]

    scored = []
    for p in candidates:
        s, reasons = score_program(profile, p, today)
        scored.append({
            "program": p,
            "score": s,
            "explanation": explain_match(profile, p, reasons, today),
        })

    scored.sort(key=lambda x: (-x["score"], x["program"]["deadline"]))
    return scored