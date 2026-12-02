"""Спільні допоміжні функції для сторінок Streamlit-застосунку."""

import streamlit as st

from taskhub import TaskHubError, format_text, load_tasks, save_tasks


def get_tasks():
    """Завантажує завдання з tasks.json (при помилці файлу показує її й зупиняє сторінку)."""
    try:
        return load_tasks()
    except TaskHubError as e:
        st.error(str(e))
        st.stop()


def flash(kind, message):
    """Запам'ятовує повідомлення, щоб показати його після перезапуску сторінки."""
    st.session_state["_flash"] = (kind, message)


def show_flash():
    """Показує (один раз) повідомлення, збережене через flash()."""
    item = st.session_state.pop("_flash", None)
    if item:
        kind, message = item
        getattr(st, kind)(message)


def run_action(action, tasks, *args):
    """
    Виконує операцію з task_service, зберігає результат у файл і перезапускає сторінку.
    Якщо введення некоректне — показує помилку й нічого не змінює.
    """
    try:
        message = action(tasks, *args)
        save_tasks(tasks)
    except TaskHubError as e:
        st.error(str(e))
        return
    flash("success", message)
    st.rerun()


def task_label(index, task):
    """Підпис завдання для списків вибору: '3. ✔ купити хліб ×2'."""
    mark = "✔" if task["done"] else "○"
    return f"{index + 1}. {mark} {format_text(task)}"
