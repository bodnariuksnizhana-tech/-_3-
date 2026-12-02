#!/usr/bin/env python3
"""
TaskHub REPL — інтерактивна консоль (Read–Eval–Print Loop).

Програма в циклі читає команду, виконує її і показує результат.
Команди ті самі, що й у taskhub.py (argparse), лише без "python taskhub.py":

    taskhub> add Купити молоко
    taskhub> show --pending
    taskhub> print -o звіт.pdf --pending
    taskhub> help
    taskhub> exit

Запуск:
    python cli_repl.py
"""

import shlex
import sys

from taskhub import TaskHubError, build_parser

PROMPT = "taskhub> "

HELP = """Доступні команди:
  add <текст>                      додати завдання
  show [--pending | --done]        показати список
  edit <№> <текст>                 змінити текст
  done <№> [--all]                 позначити виконаним
  undone <№> [--all]               зняти позначку
  delete <№> [--all]               видалити
  clear [--done]                   очистити список
  print [-o файл.pdf] [--pending | --done] [--title ТЕКСТ] [--qr ТЕКСТ]
                                   зберегти список у PDF з QR-кодом
  help [команда]                   довідка (напр. help print)
  exit                             вихід"""


def execute(line, parser):
    """Розбирає один рядок і виконує команду. Повертає False, якщо треба вийти."""
    try:
        words = shlex.split(line)  # лапки працюють: add "купити хліб"
    except ValueError as e:
        print(f"Помилка: {e}")
        return True
    if not words:
        return True

    command = words[0].lower()
    if command in ("exit", "quit", "вихід"):
        return False
    if command in ("help", "?"):
        if len(words) > 1:
            words = [words[1], "--help"]  # довідка argparse для однієї команди
        else:
            print(HELP)
            return True

    try:
        args = parser.parse_args(words)
        args.func(args)
    except TaskHubError as e:
        print(f"Помилка: {e}")
    except SystemExit:
        # argparse завершує програму при помилці або --help; у REPL просто продовжуємо
        pass
    return True


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    parser = build_parser()
    print("TaskHub REPL. Введіть help для довідки, exit для виходу.")
    while True:
        try:
            line = input(PROMPT)
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not execute(line, parser):
            break
    print("До побачення!")


if __name__ == "__main__":
    main()
