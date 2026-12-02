# TaskHub: друк у PDF (сервіс Printer)

Продовження TaskHub CLI, GUI та Streamlit. До застосунку додано сервіс
**Printer** (`printer.py`), який формує PDF-файл зі списком завдань:

- створює PDF (бібліотека **fpdf2**);
- виводить таблицю завдань (дані готуються через **pandas**);
- показує статус кожного завдання («✔ Виконано» або «○ Не виконано») і загальну статистику;
- додає QR-код (бібліотека **qrcode**) з підсумком списку або власним посиланням;
- оформлює сторінки: шапка, картки статистики, індикатор виконання, нумерація сторінок;
- зберігає PDF у файл (типово `exports/tasks_<дата>.pdf`).

Друк доступний в усіх інтерфейсах: CLI (argparse, REPL, click, typer), GUI та WEB.

## Встановлення

```
python -m pip install -r requirements.txt
```

> Потрібна саме бібліотека `fpdf2` (у коді імпортується як `from fpdf import FPDF`).
> Якщо раніше встановлювали стару `fpdf`, спочатку видаліть її: `pip uninstall fpdf`.

Стандартні шрифти PDF не підтримують кирилицю, тому шрифт DejaVu Sans лежить у папці `fonts/`.

## Команда print

| Підхід   | Команда |
|----------|---------|
| argparse | `python taskhub.py print -o звіт.pdf --pending --title "На завтра"` |
| REPL     | `python cli_repl.py`, далі в консолі: `print -o звіт.pdf --pending` |
| click    | `python cli_click.py print -o звіт.pdf --status pending` |
| typer    | `python cli_typer.py print -o звіт.pdf --status pending --qr https://...` |

Параметри (усі необов'язкові):

- `-o / --output`: шлях до PDF (без нього файл з'явиться в `exports/`);
- фільтр: `--pending` / `--done` (argparse, REPL) або `--status all|pending|done` (click, typer);
- `--title`: заголовок документа;
- `--qr`: текст або посилання для QR-коду (без нього там буде підсумок списку).

Довідка: `python cli_click.py print --help` (аналогічно для інших).

## GUI

```
python gui.py
```

Кнопка **«🖨 Друк у PDF»** або меню **Файл → Друк у PDF...** питає, куди зберегти файл,
і друкує ті завдання, що зараз показані у таблиці (з урахуванням фільтра).
Після збереження PDF можна одразу відкрити.

## WEB (Streamlit)

```
python -m streamlit run app.py
```

Сторінка **«Друк у PDF»** дозволяє задати заголовок, фільтр і вміст QR-коду,
показує попередній перегляд таблиці та QR-коду, формує PDF і дає його завантажити.

## Структура

```
printer.py          сервіс Printer: PDF, таблиця, статуси, QR-код, збереження
taskhub.py          базова логіка + CLI на argparse (команда print)
cli_repl.py         CLI у вигляді REPL (інтерактивна консоль)
cli_click.py        CLI на click
cli_typer.py        CLI на typer
gui.py              GUI (FreeSimpleGUI) з кнопкою та пунктом меню друку
app.py              Streamlit: навігація
task_service.py     операції над завданнями
common.py           допоміжні функції для сторінок
views/
  home_view.py      головна
  list_view.py      список
  add_view.py       додавання
  manage_view.py    керування
  print_view.py     друк у PDF
fonts/              шрифт DejaVu Sans (кирилиця в PDF)
```
