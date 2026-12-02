"""Сторінка керування: редагування, статус, видалення, очищення."""

import streamlit as st

from common import get_tasks, run_action, show_flash, task_label
from task_service import clear_tasks, delete_task, edit_task, set_status
from taskhub import get_count

show_flash()
st.title("🛠️ Керування завданнями")

tasks = get_tasks()
if not tasks:
    st.info("Список завдань порожній. Спершу додайте завдання.")
    st.stop()

# --- вибір завдання ---
selected = st.selectbox(
    "Виберіть завдання",
    options=list(range(len(tasks))),
    index=None,
    placeholder="Оберіть завдання зі списку…",
    format_func=lambda i: task_label(i, tasks[i]),
)

all_repeats = False
if selected is not None and get_count(tasks[selected]) > 1:
    all_repeats = st.checkbox(
        "Усі повторення (як --all у CLI)",
        help="Без галочки дія стосується лише одного повторення.",
    )


def need_selection():
    """Перевірка: чи вибрано завдання. Якщо ні — показує помилку."""
    if selected is None:
        st.error("Спочатку виберіть завдання зі списку.")
        return False
    return True


# --- статус ---
st.subheader("Статус")
col_done, col_undone = st.columns(2)
if col_done.button("✔ Позначити виконаним", use_container_width=True):
    if need_selection():
        run_action(set_status, tasks, selected, True, all_repeats)
if col_undone.button("↩ Позначити невиконаним", use_container_width=True):
    if need_selection():
        run_action(set_status, tasks, selected, False, all_repeats)

# --- редагування ---
st.subheader("Редагування")
default_text = tasks[selected]["text"] if selected is not None else ""
with st.form("edit_form"):
    new_text = st.text_input(
        "Новий текст", value=default_text, max_chars=200,
        key=f"edit_text_{selected}",  # ключ залежить від вибору, щоб поле оновлювалось
    )
    edit_clicked = st.form_submit_button("Зберегти зміни")
if edit_clicked and need_selection():
    run_action(edit_task, tasks, selected, new_text)

# --- видалення ---
st.subheader("Видалення")
confirm_delete = st.checkbox("Підтверджую видалення")
if st.button("🗑 Видалити", type="primary"):
    if need_selection():
        if not confirm_delete:
            st.error("Поставте галочку «Підтверджую видалення».")
        else:
            run_action(delete_task, tasks, selected, all_repeats)

# --- очищення ---
st.subheader("Очищення списку")
confirm_clear = st.checkbox("Підтверджую очищення")
col_cd, col_ca = st.columns(2)
if col_cd.button("Очистити виконані", use_container_width=True):
    if not confirm_clear:
        st.error("Поставте галочку «Підтверджую очищення».")
    else:
        run_action(clear_tasks, tasks, True)
if col_ca.button("Очистити все", use_container_width=True):
    if not confirm_clear:
        st.error("Поставте галочку «Підтверджую очищення».")
    else:
        run_action(clear_tasks, tasks, False)
