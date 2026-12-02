"""Сторінка додавання завдання."""

import streamlit as st

from common import get_tasks, run_action, show_flash
from task_service import add_task

show_flash()
st.title("➕ Додати завдання")
st.caption("Якщо таке завдання вже є серед невиконаних, збільшиться лічильник (×2, ×3…).")

tasks = get_tasks()

with st.form("add_form", clear_on_submit=True):
    text = st.text_input("Текст завдання", max_chars=200, placeholder="Наприклад: купити хліб")
    submitted = st.form_submit_button("Додати", type="primary")

if submitted:
    # порожній текст, завеликий текст тощо перевіряє validate_text() усередині add_task
    run_action(add_task, tasks, text)
