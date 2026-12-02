"""
Операції над списком завдань (без інтерфейсу).

Це та сама логіка, що була в GUI-версії (gui.py), винесена в окремий модуль,
щоб її могли використовувати всі сторінки Streamlit-застосунку.
Кожна функція змінює список у пам'яті та повертає текст повідомлення;
помилки введення сигналізуються через TaskHubError.
"""

from taskhub import (
    TaskHubError,
    change_status,
    find_duplicate,
    format_text,
    get_count,
    now,
    set_count,
    validate_text,
)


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
    if not tasks:
        raise TaskHubError("Список завдань порожній.")
    if only_done:
        removed = sum(get_count(t) for t in tasks if t["done"])
        if removed == 0:
            raise TaskHubError("Виконаних завдань немає.")
        tasks[:] = [t for t in tasks if not t["done"]]
        return f"Видалено виконаних завдань: {removed}"
    removed = sum(get_count(t) for t in tasks)
    tasks.clear()
    return f"Список очищено. Видалено завдань: {removed}"


def summary(tasks):
    """Повертає (всього, виконано, залишилось) з урахуванням повторів."""
    total = sum(get_count(t) for t in tasks)
    done = sum(get_count(t) for t in tasks if t["done"])
    return total, done, total - done
