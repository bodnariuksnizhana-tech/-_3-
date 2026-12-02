"""
TaskHub Streamlit — багатосторінковий вебзастосунок для керування завданнями.

Запуск:
    streamlit run app.py
"""

import streamlit as st

from common import get_tasks
from task_service import summary

st.set_page_config(page_title="TaskHub", page_icon="✅", layout="wide")

pages = [
    st.Page("views/home_view.py", title="Головна", icon="🏠", default=True),
    st.Page("views/list_view.py", title="Список завдань", icon="📋"),
    st.Page("views/add_view.py", title="Додати завдання", icon="➕"),
    st.Page("views/manage_view.py", title="Керування", icon="🛠️"),
    st.Page("views/print_view.py", title="Друк у PDF", icon="🖨️"),
]
current = st.navigation(pages)

# бічна панель з коротким підсумком — однакова на всіх сторінках
total, done, pending = summary(get_tasks())
st.sidebar.markdown("### TaskHub")
st.sidebar.caption(f"Всього: {total} · Виконано: {done} · Залишилось: {pending}")

current.run()
