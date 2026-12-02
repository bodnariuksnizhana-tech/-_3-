"""Головна сторінка: огляд і статистика."""

import pandas as pd
import streamlit as st

from common import get_tasks, show_flash
from task_service import summary
from taskhub import format_text, get_count

show_flash()
st.title("✅ TaskHub")
st.write(
    "Вебверсія менеджера завдань. Це продовження TaskHub CLI та GUI: "
    "ті самі дані (`tasks.json`) і та сама логіка, але тепер у браузері."
)

tasks = get_tasks()
total, done, pending = summary(tasks)

col1, col2, col3 = st.columns(3)
col1.metric("Всього", total)
col2.metric("Виконано", done)
col3.metric("Залишилось", pending)

if total:
    st.progress(done / total, text=f"Виконано {done} з {total}")

    chart_data = pd.DataFrame(
        {"Кількість": [pending, done]}, index=["Невиконані", "Виконані"]
    )
    st.bar_chart(chart_data)

    repeated = [t for t in tasks if get_count(t) > 1]
    if repeated:
        st.subheader("Повторювані завдання")
        for t in sorted(repeated, key=get_count, reverse=True):
            st.write(f"• {format_text(t)}")
else:
    st.info("Список порожній. Додайте перше завдання на сторінці «Додати завдання».")

st.subheader("Сторінки")
st.page_link("views/list_view.py", label="Список завдань", icon="📋")
st.page_link("views/add_view.py", label="Додати завдання", icon="➕")
st.page_link("views/manage_view.py", label="Керування", icon="🛠️")
st.page_link("views/print_view.py", label="Друк у PDF", icon="🖨️")
