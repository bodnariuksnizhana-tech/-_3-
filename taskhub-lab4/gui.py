#!/usr/bin/env python3
"""
TaskHub GUI — графічний застосунок для керування списком завдань (FreeSimpleGUI).

Використовує ті самі дані (tasks.json) і ту саму логіку, що й TaskHub CLI
(файл taskhub.py має лежати в одній папці з gui.py).

Друк: кнопка «Друк у PDF» або меню «Файл → Друк у PDF...» зберігає
показані в таблиці завдання у PDF-файл (сервіс Printer, printer.py).

Запуск:
    python gui.py
"""

import os
import sys
import webbrowser

import FreeSimpleGUI as sg

from printer import STATUS_FILTERS, Printer

from taskhub import (
    TaskHubError,
    change_status,
    find_duplicate,
    format_text,
    get_count,
    load_tasks,
    now,
    save_tasks,
    set_count,
    validate_text,
)


# ---------- Операції над списком (ті самі, що в CLI-командах) ----------

def add_task(tasks, text):
    """Додає завдання; якщо таке вже є серед невиконаних — збільшує лічильник."""
    text = validate_text(text)
    dup = find_duplicate(tasks, text, done=False)
    if dup is not None:
        set_count(tasks[dup], get_count(tasks[dup]) + 1)
        return f"Таке завдання вже є, лічильник збільшено: {format_text(tasks[dup])}"
    tasks.append({"text": text, "done": False, "created": now()})
    return f"Додано завдання: {text}"


def edit_task(tasks, idx, text):
    """Змінює текст завдання; якщо новий текст уже є — записи об'єднуються."""
    text = validate_text(text)
    old = tasks[idx]["text"]
    if text == old:
        raise TaskHubError("Текст не змінився.")
    tasks[idx]["text"] = text

    dup = find_duplicate(tasks, text, tasks[idx]["done"], skip=idx)
    if dup is not None:
        set_count(tasks[dup], get_count(tasks[dup]) + get_count(tasks[idx]))
        tasks.pop(idx)
        return f"Змінено й об'єднано з наявним завданням: '{old}' → '{text}'"
    return f"Змінено: '{old}' → '{text}'"


def delete_task(tasks, idx, all_repeats):
    """Видаляє одне повторення (або весь запис, якщо all_repeats=True)."""
    task = tasks[idx]
    n = get_count(task)
    if all_repeats or n == 1:
        tasks.pop(idx)
        return f"Видалено: {format_text(task)}"
    set_count(task, n - 1)
    return f"Видалено одне повторення, лишилось: {format_text(task)}"


def set_status(tasks, idx, value, all_repeats):
    """Позначає завдання виконаним (value=True) або невиконаним (value=False)."""
    task = tasks[idx]
    state = "виконане" if value else "невиконане"
    if task["done"] == value:
        raise TaskHubError(f"Це завдання вже позначене як {state}.")
    amount = get_count(task) if all_repeats else 1
    moved = change_status(tasks, idx, value, amount)
    return f"Позначено як {state}: {format_text(moved)}"


def clear_tasks(tasks, only_done):
    """Очищає список повністю або лише виконані завдання."""
    if only_done:
        removed = sum(get_count(t) for t in tasks if t["done"])
        tasks[:] = [t for t in tasks if not t["done"]]
        return f"Видалено виконаних завдань: {removed}"
    removed = sum(get_count(t) for t in tasks)
    tasks.clear()
    return f"Список очищено. Видалено завдань: {removed}"


# ---------- Друк у PDF ----------

def open_file(path):
    """Відкриває файл програмою за замовчуванням (на Windows — через os.startfile)."""
    if sys.platform.startswith("win"):
        os.startfile(path)
    else:
        webbrowser.open(f"file://{path}")


def print_tasks(tasks, flt):
    """
    Питає, куди зберегти PDF, і створює його через сервіс Printer.
    Друкуються ті завдання, що зараз показані фільтром. Повертає повідомлення або None.
    """
    path = sg.popup_get_file(
        f"Куди зберегти PDF? ({STATUS_FILTERS[flt].lower()})",
        title="Друк у PDF",
        save_as=True,
        default_path="tasks.pdf",
        default_extension=".pdf",
        file_types=(("PDF-файли", "*.pdf"),),
    )
    if not path:  # натиснули Cancel
        return None
    path = Printer(title="Список завдань").save(tasks, path, status=flt)
    if sg.popup_yes_no(f"PDF збережено:\n{path}\n\nВідкрити файл?", title="Друк у PDF") == "Yes":
        open_file(path)
    return f"PDF збережено: {path}"


# ---------- Допоміжні функції інтерфейсу ----------

HEADINGS = ["№", "Стан", "Завдання", "К-сть", "Створено"]


def get_filter(values):
    if values["-F_PEND-"]:
        return "pending"
    if values["-F_DONE-"]:
        return "done"
    return "all"


def build_rows(tasks, flt):
    """Повертає рядки таблиці та список індексів завдань, які показані."""
    rows, visible = [], []
    for i, t in enumerate(tasks):
        if flt == "pending" and t["done"]:
            continue
        if flt == "done" and not t["done"]:
            continue
        rows.append([
            i + 1,
            "✔" if t["done"] else "",
            t["text"],
            get_count(t),
            t.get("created", ""),
        ])
        visible.append(i)
    return rows, visible


def refresh(window, tasks, flt):
    """Оновлює таблицю й підсумок. Повертає індекси показаних завдань."""
    rows, visible = build_rows(tasks, flt)
    gray = [(r, "gray50") for r, i in enumerate(visible) if tasks[i]["done"]]
    window["-TABLE-"].update(values=rows, row_colors=gray)

    total = sum(get_count(t) for t in tasks)
    completed = sum(get_count(t) for t in tasks if t["done"])
    window["-SUMMARY-"].update(
        f"Всього: {total} | Виконано: {completed} | Залишилось: {total - completed}"
    )
    return visible


def get_selected(values, visible):
    """Повертає індекс вибраного завдання або кидає помилку, якщо нічого не вибрано."""
    selected = values["-TABLE-"]
    if not selected:
        raise TaskHubError("Спочатку виберіть завдання у списку.")
    return visible[selected[0]]


def make_window():
    sg.theme("LightBlue2")
    menu = [["Файл", ["Друк у PDF...::-PRINT-", "---", "Вихід::-EXIT-"]]]
    layout = [
        [sg.Menu(menu, key="-MENU-")],
        [
            sg.Text("Нове завдання:"),
            sg.Input(key="-TEXT-", size=(45, 1), focus=True),
            sg.Button("Додати", key="-ADD-", bind_return_key=True),
        ],
        [
            sg.Text("Показати:"),
            sg.Radio("Усі", "FLT", default=True, key="-F_ALL-", enable_events=True),
            sg.Radio("Невиконані", "FLT", key="-F_PEND-", enable_events=True),
            sg.Radio("Виконані", "FLT", key="-F_DONE-", enable_events=True),
        ],
        [
            sg.Table(
                values=[],
                headings=HEADINGS,
                key="-TABLE-",
                col_widths=[4, 6, 40, 6, 16],
                auto_size_columns=False,
                justification="left",
                num_rows=12,
                select_mode=sg.TABLE_SELECT_MODE_BROWSE,
                enable_events=True,
                expand_x=True,
                expand_y=True,
            )
        ],
        [sg.Text("", key="-SUMMARY-", size=(60, 1))],
        [sg.Checkbox("Усі повторення (як --all у CLI)", key="-ALL-")],
        [
            sg.Button("Редагувати", key="-EDIT-"),
            sg.Button("Виконано", key="-DONE-"),
            sg.Button("Не виконано", key="-UNDONE-"),
            sg.Button("Видалити", key="-DELETE-"),
        ],
        [
            sg.Button("Очистити виконані", key="-CLEAR_DONE-"),
            sg.Button("Очистити все", key="-CLEAR_ALL-"),
            sg.Push(),
            sg.Button("🖨 Друк у PDF", key="-PRINT-", button_color=("white", "#2563eb")),
            sg.Button("Вихід", key="-EXIT-"),
        ],
        [sg.Text("", key="-STATUS-", size=(80, 1), text_color="darkgreen")],
    ]
    return sg.Window("TaskHub GUI", layout, finalize=True, resizable=True)


# ---------- Головний цикл ----------

def main():
    try:
        tasks = load_tasks()
    except TaskHubError as e:
        sg.popup_error(str(e), title="Помилка")
        return 1

    window = make_window()
    visible = refresh(window, tasks, "all")

    while True:
        event, values = window.read()
        if isinstance(event, str) and "::" in event:  # пункт меню "Текст::-KEY-"
            event = event.split("::")[1]
        if event in (sg.WINDOW_CLOSED, "-EXIT-"):
            break

        message = None
        try:
            if event == "-ADD-":
                message = add_task(tasks, values["-TEXT-"])
                window["-TEXT-"].update("")

            elif event == "-EDIT-":
                idx = get_selected(values, visible)
                new_text = sg.popup_get_text(
                    "Новий текст завдання:",
                    title="Редагування",
                    default_text=tasks[idx]["text"],
                )
                if new_text is None:  # натиснули Cancel
                    continue
                message = edit_task(tasks, idx, new_text)

            elif event in ("-DONE-", "-UNDONE-"):
                idx = get_selected(values, visible)
                message = set_status(tasks, idx, event == "-DONE-", values["-ALL-"])

            elif event == "-DELETE-":
                idx = get_selected(values, visible)
                if values["-ALL-"] and get_count(tasks[idx]) > 1:
                    answer = sg.popup_yes_no(
                        f"Видалити всі повторення: {format_text(tasks[idx])}?",
                        title="Підтвердження",
                    )
                    if answer != "Yes":
                        continue
                message = delete_task(tasks, idx, values["-ALL-"])

            elif event in ("-CLEAR_DONE-", "-CLEAR_ALL-"):
                if not tasks:
                    raise TaskHubError("Список завдань порожній.")
                only_done = event == "-CLEAR_DONE-"
                question = ("Видалити всі виконані завдання?" if only_done
                            else "Видалити ВСІ завдання?")
                if sg.popup_yes_no(question, title="Підтвердження") != "Yes":
                    continue
                message = clear_tasks(tasks, only_done)

            elif event == "-PRINT-":
                # список не змінюється, тому лише показуємо результат
                result = print_tasks(tasks, get_filter(values))
                if result:
                    window["-STATUS-"].update(result, text_color="darkgreen")

            # зміна фільтра або вибір рядка — лише перемальовуємо таблицю
            if message is not None:
                save_tasks(tasks)
                window["-STATUS-"].update(message, text_color="darkgreen")

        except TaskHubError as e:
            window["-STATUS-"].update(str(e), text_color="red")
            sg.popup_error(str(e), title="Помилка")

        if event != "-TABLE-":
            visible = refresh(window, tasks, get_filter(values))

    window.close()
    return 0


if __name__ == "__main__":
    main()
