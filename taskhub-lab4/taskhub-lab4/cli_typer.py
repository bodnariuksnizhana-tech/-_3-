#!/usr/bin/env python3
"""
TaskHub CLI на бібліотеці typer.

Typer будує команди з підписів функцій і анотацій типів.
Ті самі дані (tasks.json) і та сама логіка, що в taskhub.py (argparse).

Приклади:
    python cli_typer.py add Купити молоко
    python cli_typer.py show --status pending
    python cli_typer.py done 1 --all
    python cli_typer.py print
    python cli_typer.py print -o звіт.pdf --status done --qr https://example.com
    python cli_typer.py --help
"""

import sys
from enum import Enum
from typing import List, Optional

import typer

from printer import Printer
from task_service import add_task, set_status, summary
from taskhub import TaskHubError, format_text, load_tasks, save_tasks, validate_index

app = typer.Typer(help="TaskHub (typer) — керування списком завдань.", add_completion=False)


class Status(str, Enum):
    all = "all"
    pending = "pending"
    done = "done"


def fail(error):
    typer.secho(f"Помилка: {error}", fg=typer.colors.RED, err=True)
    raise typer.Exit(code=1)


@app.callback()
def setup():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")


@app.command(help="Додати нове завдання.")
def add(text: List[str] = typer.Argument(..., help="текст завдання")):
    try:
        tasks = load_tasks()
        message = add_task(tasks, " ".join(text))
        save_tasks(tasks)
    except TaskHubError as e:
        fail(e)
    typer.echo(f"✔ {message}")


@app.command(help="Показати список завдань.")
def show(status: Status = typer.Option(Status.all, help="які завдання показати")):
    try:
        tasks = load_tasks()
    except TaskHubError as e:
        fail(e)
    if not tasks:
        typer.echo("Список завдань порожній.")
        return
    for i, t in enumerate(tasks, start=1):
        if (status == Status.pending and t["done"]) or (status == Status.done and not t["done"]):
            continue
        mark = typer.style("[x]", fg=typer.colors.GREEN) if t["done"] else "[ ]"
        typer.echo(f"{i:>3}. {mark} {format_text(t)}  ({t.get('created', '')})")
    total, done_count, pending = summary(tasks)
    typer.echo(f"\nВсього: {total} | Виконано: {done_count} | Залишилось: {pending}")


@app.command(help="Позначити завдання виконаним.")
def done(
    number: str = typer.Argument(..., help="номер завдання"),
    all_repeats: bool = typer.Option(False, "--all", help="усі повторення одразу"),
):
    try:
        tasks = load_tasks()
        idx = validate_index(number, tasks)
        message = set_status(tasks, idx, True, all_repeats)
        save_tasks(tasks)
    except TaskHubError as e:
        fail(e)
    typer.echo(message)


@app.command("print", help="Зберегти список завдань у PDF з QR-кодом.")
def print_tasks(
    output: Optional[str] = typer.Option(None, "--output", "-o",
                                         help="шлях до PDF (типово exports/tasks_<дата>.pdf)"),
    status: Status = typer.Option(Status.all, help="які завдання друкувати"),
    title: str = typer.Option("Список завдань", help="заголовок документа"),
    qr: Optional[str] = typer.Option(None, help="текст або посилання для QR-коду (типово — підсумок)"),
):
    try:
        tasks = load_tasks()
        path = Printer(title=title, qr_data=qr).save(tasks, output, status.value)
    except TaskHubError as e:
        fail(e)
    typer.echo(f"🖨 PDF збережено: {path}")


if __name__ == "__main__":
    app()
