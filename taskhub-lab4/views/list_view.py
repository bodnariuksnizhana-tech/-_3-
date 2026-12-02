"""Сторінка зі списком завдань, фільтром і пошуком."""

import streamlit as st

from common import get_tasks, show_flash
from taskhub import get_count

show_flash()
st.title("📋 Список завдань")

tasks = get_tasks()
if not tasks:
    st.info("Список завдань порожній.")
    st.stop()

col_filter, col_search = st.columns([1, 2])
with col_filter:
    flt = st.radio("Показати", ["Усі", "Невиконані", "Виконані"], horizontal=True)
with col_search:
    query = st.text_input("Пошук за текстом", placeholder="Введіть частину тексту…")

rows = []
for i, t in enumerate(tasks):
    if flt == "Невиконані" and t["done"]:
        continue
    if flt == "Виконані" and not t["done"]:
        continue
    if query.strip() and query.strip().casefold() not in t["text"].casefold():
        continue
    rows.append({
        "№": i + 1,
        "Стан": "✔ Виконано" if t["done"] else "○ Активне",
        "Завдання": t["text"],
        "К-сть": get_count(t),
        "Створено": t.get("created", ""),
    })

if rows:
    st.dataframe(rows, hide_index=True, use_container_width=True)
    st.caption(f"Показано записів: {len(rows)} з {len(tasks)}")
else:
    st.warning("Немає завдань за обраним фільтром або пошуком.")
