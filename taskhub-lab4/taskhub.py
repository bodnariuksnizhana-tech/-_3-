#!/usr/bin/env python3
"""
TaskHub CLI — консольний застосунок для керування списком завдань.

Однакові завдання не дублюються: замість кількох записів зберігається
один із лічильником (поле "count"), у списку це виглядає як "текст ×3".

Приклади запуску:
    python taskhub.py add "Купити молоко"
    python taskhub.py add "Купити молоко"      # -> "Купити молоко ×2"
    python taskhub.py show
    python taskhub.py show --pending
    python taskhub.py edit 1 "Купити молоко і хліб"
    python taskhub.py done 1           # одне повторення (×3 -> ×2 + 1 виконане)
    python taskhub.py done 1 --all     # усі повторення одразу
    python taskhub.py undone 1
    python taskhub.py delete 1         # одне повторення
    python taskhub.py delete 1 --all   # весь запис
    python taskhub.py clear
    python taskhub.py print                       # PDF у папку exports/
    python taskhub.py print -o звіт.pdf --pending  # лише невиконані у вказаний файл
"""

import argparse
import json
import os
import sys
from datetime import datetime

# У зібраному .exe (PyInstaller) __file__ вказує на тимчасову папку,
# тому дані зберігаємо поруч із самим .exe
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "tasks.json")


class TaskHubError(Exception):
    """Помилка валідації або роботи з даними."""


# ---------- Робота з файлом ----------

def load_tasks():
    """Завантажує список завдань із JSON-файлу."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError:
        raise TaskHubError(f"Файл {DATA_FILE} пошкоджений (некоректний JSON).")
    if not isinstance(data, list):
        raise TaskHubError(f"Файл {DATA_FILE} має неправильну структуру.")
    return data


def save_tasks(tasks):
    """Зберігає список завдань у JSON-файл."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)


# ---------- Валідація ----------

def validate_text(text):
    text = (text or "").strip()
    if not text:
        raise TaskHubError("Текст завдання не може бути порожнім.")
    if len(text) > 200:
        raise TaskHubError("Текст завдання занадто довгий (максимум 200 символів).")
    return text


def validate_index(raw, tasks):
    """Перевіряє номер завдання (нумерація з 1) і повертає індекс у списку."""
    try:
        num = int(raw)
    except (TypeError, ValueError):
        raise TaskHubError(f"Номер завдання має бути цілим числом, отримано: '{raw}'.")
    if not tasks:
        raise TaskHubError("Список завдань порожній.")
    if num < 1 or num > len(tasks):
        raise TaskHubError(f"Невалідний номер: {num}. Допустимо від 1 до {len(tasks)}.")
    return num - 1


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------- Однакові завдання ----------

def get_count(task):
    """Скільки однакових завдань згруповано в записі (у старих записах поля немає = 1)."""
    return task.get("count", 1)


def set_count(task, value):
    """Зберігає лічильник лише якщо він більший за 1, щоб JSON лишався компактним."""
    if value > 1:
        task["count"] = value
    else:
        task.pop("count", None)


def format_text(task):
    """Текст завдання з лічильником, напр. 'покормити кота ×3'."""
    n = get_count(task)
    return f"{task['text']} ×{n}" if n > 1 else task["text"]


def find_duplicate(tasks, text, done, skip=None):
    """Шукає завдання з таким самим текстом і статусом (регістр не важливий)."""
    key = text.casefold()
    for i, t in enumerate(tasks):
        if i == skip:
            continue
        if t["text"].casefold() == key and t["done"] == done:
            return i
    return None


# ---------- Команди ----------

def cmd_add(args):
    tasks = load_tasks()
    text = validate_text(" ".join(args.text))

    dup = find_duplicate(tasks, text, done=False)
    if dup is not None:
        set_count(tasks[dup], get_count(tasks[dup]) + 1)
        save_tasks(tasks)
        print(f"✔ Таке завдання вже є (#{dup + 1}), лічильник збільшено: {format_text(tasks[dup])}")
        return

    tasks.append({"text": text, "done": False, "created": now()})
    save_tasks(tasks)
    print(f"✔ Додано завдання #{len(tasks)}: {text}")


def cmd_show(args):
    tasks = load_tasks()
    if not tasks:
        print("Список завдань порожній.")
        return
    shown = 0
    for i, t in enumerate(tasks, start=1):
        if args.pending and t["done"]:
            continue
        if args.done and not t["done"]:
            continue
        mark = "[x]" if t["done"] else "[ ]"
        print(f"{i:>3}. {mark} {format_text(t)}  ({t.get('created', '')})")
        shown += 1
    if shown == 0:
        print("Немає завдань за обраним фільтром.")
    # у підсумку враховуємо всі повтори
    total = sum(get_count(t) for t in tasks)
    completed = sum(get_count(t) for t in tasks if t["done"])
    print(f"\nВсього: {total} | Виконано: {completed} | Залишилось: {total - completed}")


def cmd_edit(args):
    tasks = load_tasks()
    idx = validate_index(args.number, tasks)
    text = validate_text(" ".join(args.text))
    old = tasks[idx]["text"]
    tasks[idx]["text"] = text

    # якщо після зміни такий текст уже є — зливаємо записи в один
    dup = find_duplicate(tasks, text, tasks[idx]["done"], skip=idx)
    if dup is not None:
        set_count(tasks[dup], get_count(tasks[dup]) + get_count(tasks[idx]))
        tasks.pop(idx)
        save_tasks(tasks)
        new_num = dup + 1 if dup < idx else dup
        print(f"✎ Завдання змінено: '{old}' → '{text}'. Така задача вже була, "
              f"об'єднано в #{new_num}: {format_text(tasks[new_num - 1])}")
        return

    save_tasks(tasks)
    print(f"✎ Завдання #{idx + 1} змінено: '{old}' → '{text}'")


def cmd_delete(args):
    tasks = load_tasks()
    idx = validate_index(args.number, tasks)
    task = tasks[idx]
    n = get_count(task)

    if args.all or n == 1:
        tasks.pop(idx)
        save_tasks(tasks)
        print(f"✖ Видалено завдання #{idx + 1}: {format_text(task)}")
    else:
        set_count(task, n - 1)
        save_tasks(tasks)
        print(f"✖ Видалено одне повторення, лишилось: {format_text(task)}")


def change_status(tasks, idx, value, amount):
    """
    Переводить `amount` повторень завдання idx у статус value (виконане/невиконане).
    Якщо amount покриває весь запис — переноситься увесь запис, інакше
    лічильник зменшується, а решта йде в окремий запис з новим статусом.
    Повертає запис, у якому опинились перенесені повторення.
    """
    task = tasks[idx]
    if amount >= get_count(task):
        tasks.pop(idx)
        task["done"] = value
        moved = task
        position = idx
    else:
        set_count(task, get_count(task) - amount)
        moved = {"text": task["text"], "done": value, "created": task.get("created", now())}
        set_count(moved, amount)
        position = idx + 1

    # якщо вже є запис із таким текстом і таким статусом — додаємо до нього
    dup = find_duplicate(tasks, moved["text"], value)
    if dup is not None:
        set_count(tasks[dup], get_count(tasks[dup]) + amount)
        return tasks[dup]
    tasks.insert(position, moved)
    return moved


def cmd_done(args, value=True):
    tasks = load_tasks()
    idx = validate_index(args.number, tasks)
    task = tasks[idx]
    state = "виконане" if value else "невиконане"
    if task["done"] == value:
        raise TaskHubError(f"Завдання #{idx + 1} вже позначене як {state}.")

    amount = get_count(task) if args.all else 1
    moved = change_status(tasks, idx, value, amount)
    save_tasks(tasks)
    if amount > 1:
        print(f"Позначено як {state} ({amount} повторення): {format_text(moved)}")
    else:
        print(f"Завдання позначено як {state}: {format_text(moved)}")


def cmd_undone(args):
    cmd_done(args, value=False)


def cmd_clear(args):
    tasks = load_tasks()
    if args.done:
        remaining = [t for t in tasks if not t["done"]]
        save_tasks(remaining)
        removed = sum(get_count(t) for t in tasks if t["done"])
        print(f"Видалено виконаних завдань: {removed}")
    else:
        save_tasks([])
        print(f"Список очищено. Видалено завдань: {sum(get_count(t) for t in tasks)}")


def status_from_flags(args):
    """--pending / --done -> 'pending' / 'done', інакше 'all'."""
    if getattr(args, "pending", False):
        return "pending"
    if getattr(args, "done", False):
        return "done"
    return "all"


def cmd_print(args):
    # імпорт усередині функції: printer.py сам імпортує taskhub.py,
    # а решта команд працює навіть без встановлених fpdf2/qrcode
    try:
        from printer import Printer
    except ImportError as e:
        raise TaskHubError(f"Для друку потрібні бібліотеки: pip install -r requirements.txt ({e})")
    tasks = load_tasks()
    path = Printer(title=args.title, qr_data=args.qr).save(tasks, args.output, status_from_flags(args))
    print(f"🖨 PDF збережено: {path}")


# ---------- CLI ----------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="taskhub",
        description="TaskHub CLI — керування списком завдань з командного рядка.",
    )
    sub = parser.add_subparsers(dest="command", metavar="<команда>")
    sub.required = True

    p = sub.add_parser("add", help="додати нове завдання")
    p.add_argument("text", nargs="+", help="текст завдання")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("show", help="показати список завдань")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--pending", action="store_true", help="лише невиконані")
    g.add_argument("--done", action="store_true", help="лише виконані")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("edit", help="змінити текст завдання")
    p.add_argument("number", help="номер завдання")
    p.add_argument("text", nargs="+", help="новий текст")
    p.set_defaults(func=cmd_edit)

    p = sub.add_parser("delete", help="видалити завдання (одне повторення; --all — усі)")
    p.add_argument("number", help="номер завдання")
    p.add_argument("--all", action="store_true", help="видалити всі повторення одразу")
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("done", help="позначити завдання виконаним (одне повторення; --all — усі)")
    p.add_argument("number", help="номер завдання")
    p.add_argument("--all", action="store_true", help="позначити всі повторення одразу")
    p.set_defaults(func=cmd_done)

    p = sub.add_parser("undone", help="зняти позначку виконання (одне повторення; --all — усі)")
    p.add_argument("number", help="номер завдання")
    p.add_argument("--all", action="store_true", help="зняти позначку з усіх повторень")
    p.set_defaults(func=cmd_undone)

    p = sub.add_parser("clear", help="очистити список (або лише виконані з --done)")
    p.add_argument("--done", action="store_true", help="видалити лише виконані")
    p.set_defaults(func=cmd_clear)

    p = sub.add_parser("print", help="зберегти список завдань у PDF (з QR-кодом)")
    p.add_argument("-o", "--output", help="шлях до PDF (типово exports/tasks_<дата>.pdf)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--pending", action="store_true", help="лише невиконані")
    g.add_argument("--done", action="store_true", help="лише виконані")
    p.add_argument("--title", default="Список завдань", help="заголовок документа")
    p.add_argument("--qr", help="текст або посилання для QR-коду (типово — підсумок)")
    p.set_defaults(func=cmd_print)

    return parser


def main(argv=None):
    # Коректний вивід українських символів у консолі Windows
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except TaskHubError as e:
        print(f"Помилка: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
