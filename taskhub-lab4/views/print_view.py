"""Сторінка «Друк у PDF»: формує PDF зі списком завдань через сервіс Printer."""

import os
from datetime import datetime

import streamlit as st

from common import get_tasks, show_flash
from printer import (
    STATUS_FILTERS,
    Printer,
    default_qr_text,
    filter_dataframe,
    make_qr_image,
    tasks_to_dataframe,
)
from taskhub import TaskHubError

show_flash()
st.title("🖨 Друк у PDF")
st.write(
    "Сервіс **Printer** створює PDF-документ зі списком завдань, їхніми статусами "
    "та QR-кодом. Файл зберігається в папці `exports/` і доступний для завантаження."
)

tasks = get_tasks()
df_all = tasks_to_dataframe(tasks)  # pandas.DataFrame

# --- налаштування документа ---
col_left, col_right = st.columns([3, 2])
with col_left:
    title = st.text_input("Заголовок документа", value="Список завдань", max_chars=80)
    status = st.radio(
        "Які завдання друкувати",
        options=list(STATUS_FILTERS),
        format_func=STATUS_FILTERS.get,
        horizontal=True,
    )
    qr_mode = st.radio("Вміст QR-коду", ["Підсумок списку", "Власний текст або посилання"],
                       horizontal=True)
    qr_custom = ""
    if qr_mode == "Власний текст або посилання":
        qr_custom = st.text_input("Текст або посилання для QR-коду",
                                  placeholder="https://...streamlit.app")

with col_right:
    qr_text = qr_custom.strip() or default_qr_text(df_all, datetime.now().strftime("%Y-%m-%d %H:%M"))
    st.image(make_qr_image(qr_text), caption="Попередній перегляд QR-коду", width=180)

# --- попередній перегляд таблиці ---
df = filter_dataframe(df_all, status)
st.subheader(f"Що потрапить у PDF ({len(df)})")
if df.empty:
    st.info("Список завдань порожній." if df_all.empty else "Немає завдань за обраним фільтром.")
else:
    st.dataframe(df.drop(columns=["Виконано"]), hide_index=True, width="stretch")

# --- формування PDF ---
if st.button("Сформувати PDF", type="primary", icon="🖨"):
    try:
        path = Printer(title=title, qr_data=qr_custom).save(tasks, status=status)
        with open(path, "rb") as f:
            st.session_state["_pdf"] = (os.path.basename(path), f.read())
    except TaskHubError as e:
        st.error(str(e))

# кнопка завантаження лишається видимою після формування
if "_pdf" in st.session_state:
    name, data = st.session_state["_pdf"]
    st.success(f"PDF збережено у файл `exports/{name}`")
    st.download_button(
        "Завантажити PDF",
        data=data,
        file_name=name,
        mime="application/pdf",
        icon="⬇️",
        on_click="ignore",  # завантаження без перезапуску сторінки
    )
