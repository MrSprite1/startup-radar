import json
from pathlib import Path
import streamlit as st
from logic import load_programs, recommend_programs

st.set_page_config(page_title="Startup Radar", page_icon="🚀", layout="wide")

USERS_PATH = Path(__file__).parent / "data" / "users.json"


def default_profile():
    return {
        "course": "1",
        "stage": "идея",
        "interests": ["ИТ", "ИИ"],
        "goal": "грант",
    }


def load_users():
    USERS_PATH.parent.mkdir(parents=True, exist_ok=True)

    if not USERS_PATH.exists():
        default_users = {
            "demo": {
                "password": "demo123",
                "profile": default_profile(),
            }
        }
        USERS_PATH.write_text(
            json.dumps(default_users, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return default_users

    try:
        with open(USERS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
    except (json.JSONDecodeError, OSError):
        pass

    default_users = {
        "demo": {
            "password": "demo123",
            "profile": default_profile(),
        }
    }
    save_users(default_users)
    return default_users


def save_users(users):
    USERS_PATH.write_text(
        json.dumps(users, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "profile" not in st.session_state:
    st.session_state.profile = None

users = load_users()

# ================= ЭКРАН 1: ВХОД / РЕГИСТРАЦИЯ =================
if not st.session_state.logged_in:
    st.title("🚀 Startup Radar")
    st.caption("Персональный навигатор по программам ОСП МФТИ")

    with st.form("auth_form"):
        login = st.text_input("Логин")
        password = st.text_input("Пароль", type="password")

        col1, col2 = st.columns(2)
        with col1:
            submit_login = st.form_submit_button("Войти", use_container_width=True)
        with col2:
            submit_register = st.form_submit_button("Зарегистрироваться", use_container_width=True)

    if submit_login:
        if login in users and users[login]["password"] == password:
            st.session_state.logged_in = True
            st.session_state.username = login
            st.session_state.profile = users[login].get("profile", default_profile())
            st.rerun()
        else:
            st.error("Неверный логин или пароль.")

    if submit_register:
        clean_login = login.strip()
        clean_password = password.strip()

        if not clean_login or not clean_password:
            st.warning("Логин и пароль не должны быть пустыми.")
        elif len(clean_login) < 3:
            st.warning("Логин должен содержать минимум 3 символа.")
        elif len(clean_password) < 4:
            st.warning("Пароль должен содержать минимум 4 символа.")
        elif clean_login in users:
            st.error("Такой логин уже занят. Придумайте другой.")
        else:
            new_profile = default_profile()
            users[clean_login] = {
                "password": clean_password,
                "profile": new_profile,
            }
            save_users(users)

            st.session_state.logged_in = True
            st.session_state.username = clean_login
            st.session_state.profile = new_profile
            st.rerun()

    st.info("Для быстрой демонстрации: логин `demo`, пароль `demo123`")

# ================= ЭКРАН 2: ФИЛЬТРЫ + СПИСОК ПРОГРАММ =================
else:
    programs = load_programs()
    current_profile = st.session_state.profile or default_profile()

    courses = ["1", "2", "3", "4", "5", "6"]
    stages = ["нет проекта", "идея", "MVP", "продукт"]
    all_interests = ["ИТ", "ИИ", "робототехника", "биотех", "финтех", "соцпроекты"]
    goals = ["грант", "акселератор", "мероприятие", "нетворкинг"]

    with st.sidebar:
        st.header("Настройка фильтров")
        st.caption(f"Пользователь: **{st.session_state.username}**")

        course = st.selectbox(
            "Курс",
            courses,
            index=courses.index(current_profile["course"]) if current_profile["course"] in courses else 0,
        )
        stage = st.selectbox(
            "Стадия проекта",
            stages,
            index=stages.index(current_profile["stage"]) if current_profile["stage"] in stages else 1,
        )
        interests = st.multiselect(
            "Интересы / направления",
            all_interests,
            default=[i for i in current_profile["interests"] if i in all_interests],
        )
        goal = st.selectbox(
            "Цель",
            goals,
            index=goals.index(current_profile["goal"]) if current_profile["goal"] in goals else 0,
        )

        active_profile = {
            "course": course,
            "stage": stage,
            "interests": interests,
            "goal": goal,
        }

        if st.button("Сохранить профиль", use_container_width=True):
            st.session_state.profile = active_profile
            users[st.session_state.username]["profile"] = active_profile
            save_users(users)
            st.success("Профиль сохранён")

        if st.button("Выйти", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = None
            st.session_state.profile = None
            st.rerun()

    st.title("Подходящие программы ОСП")
    st.caption(
        f"Курс: {active_profile['course']} | Стадия: {active_profile['stage']} | "
        f"Цель: {active_profile['goal']} | Интересы: {', '.join(active_profile['interests']) or '—'}"
    )

    if not active_profile["interests"]:
        st.warning("Выберите хотя бы один интерес в фильтрах слева.")
    else:
        results = recommend_programs(active_profile, programs)
        if not results:
            st.info("Ничего не найдено. Попробуйте изменить фильтры слева.")
        else:
            for item in results:
                p = item["program"]
                with st.container(border=True):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.subheader(p["title"])
                        st.caption(f"Тип: {p['type']} | Формат: {p['format']}")
                    with col2:
                        st.metric("Релевантность, баллы", int(item["score"]))
                    st.write(p["description"])
                    bullets = "\n".join(f"- {reason}" for reason in item["explanation"])
                    st.markdown(f"**Почему подходит:**\n{bullets}")
                    st.link_button("Перейти к регистрации", p["link"])