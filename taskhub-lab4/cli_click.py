#!/usr/bin/env python3
"""
TaskHub CLI на бібліотеці click.

Ті самі дані (tasks.json) і та сама логіка, що в taskhub.py (argparse).

Приклади:
    python cli_click.py add Купити молоко
    python cli_click.py show --status pending
    python cli_click.py done 1 --all
    python cli_click.py print
    python cli_click.py print -o звіт.pdf --status pending --title "На завтра"
    python cli_click.py --help
"""

import sys

import click

from printer import STATUS_FILTERS, Printer
from task_service import add_task, set_status, summary
from taskhub import TaskHubError, format_text, load_tasks, save_tasks, validate_index


def run(action):
    """Виконує дію і перетворює TaskHubError на зрозуміле повідомлення click."""
    try:
        return action()
    except TaskHubError as e:
        raise click.ClickException(str(e))


@click.group(help="TaskHub (click) — керування списком завдань.")
def cli():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")


@cli.command(help="Додати нове завдання.")
@click.argument("text", nargs=-1, required=True)
def add(text):
    def action():
        tasks = load_tasks()
        message = add_task(tasks, " ".join(text))
        save_tasks(tasks)
        click.echo(f"✔ {message}")
    run(action)


@cli.command(help="Показати список завдань.")
@click.option("--status", type=click.Choice(list(STATUS_FILTERS)), default="all",
              show_default=True, help="які завдання показати")
def show(status):
    def action():
        tasks = load_tasks()
        if not tasks:
            click.echo("Список завдань порожній.")
            return
        for i, t in enumerate(tasks, start=1):
            if (status == "pending" and t["done"]) or (status == "done" and not t["done"]):
                continue
            mark = click.style("[x]", fg="green") if t["done"] else "[ ]"
            click.echo(f"{i:>3}. {mark} {format_text(t)}  ({t.get('created', '')})")
        total, done, pending = summary(tasks)
        click.echo(f"\nВсього: {total} | Виконано: {done} | Залишилось: {pending}")
    run(action)


@cli.command(help="Позначити завдання виконаним.")
@click.argument("number")
@click.option("--all", "all_repeats", is_flag=True, help="усі повторення одразу")
def done(number, all_repeats):
    def action():
        tasks = load_tasks()
        idx = validate_index(number, tasks)
        message = set_status(tasks, idx, True, all_repeats)
        save_tasks(tasks)
        click.echo(message)
    run(action)


@cli.command("print", help="Зберегти список завдань у PDF з QR-кодом.")
@click.option("-o", "--output", type=click.Path(dir_okay=False),
              help="шлях до PDF (типово exports/tasks_<дата>.pdf)")
@click.option("--status", type=click.Choice(list(STATUS_FILTERS)), default="all",
              show_default=True, help="які завдання друкувати")
@click.option("--title", default="Список завдань", show_default=True, help="заголовок документа")
@click.option("--qr", help="текст або посилання для QR-коду (типово — підсумок)")
def print_tasks(output, status, title, qr):
    def action():
        tasks = load_tasks()
        path = Printer(title=title, qr_data=qr).save(tasks, output, status)
        click.echo(f"🖨 PDF збережено: {path}")
    run(action)


if __name__ == "__main__":
    cli()
