"""
Сервіс Printer — формує PDF-файл зі списком завдань.

Використовує:
    fpdf2   — генерація PDF і оформлення сторінок (імпортується як `fpdf`);
    qrcode  — створення QR-коду з підсумком;
    pandas  — підготовка таблиці завдань і підрахунок статистики.

Сервіс не залежить від інтерфейсу, тому однаково використовується
у CLI (argparse, REPL, click, typer), GUI та Streamlit-застосунку.

Приклад:
    from printer import Printer
    path = Printer(title="Мої завдання").save(tasks)            # exports/tasks_....pdf
    path = Printer().save(tasks, "звіт.pdf", status="pending")  # лише невиконані
"""

import os
from datetime import datetime

import pandas as pd
import qrcode
from fpdf import FPDF
from fpdf.fonts import FontFace

from taskhub import BASE_DIR, TaskHubError, get_count

FONT_DIR = os.path.join(BASE_DIR, "fonts")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")

# фільтр за статусом -> підпис у документі
STATUS_FILTERS = {
    "all": "Усі завдання",
    "pending": "Лише невиконані",
    "done": "Лише виконані",
}

# кольори оформлення (RGB)
BLUE = (37, 99, 235)
DARK = (31, 41, 55)
GRAY = (107, 114, 128)
LIGHT = (243, 246, 252)
GREEN = (22, 163, 74)
ORANGE = (217, 119, 6)
BAR_BG = (229, 231, 235)


# ---------- Дані: список завдань -> pandas.DataFrame ----------

def tasks_to_dataframe(tasks):
    """Перетворює список завдань на таблицю pandas (нумерація як у CLI — з 1)."""
    rows = [
        {
            "№": i,
            "Завдання": t["text"],
            "К-сть": get_count(t),
            "Виконано": bool(t["done"]),
            "Статус": "Виконано" if t["done"] else "Не виконано",
            "Створено": t.get("created", ""),
        }
        for i, t in enumerate(tasks, start=1)
    ]
    columns = ["№", "Завдання", "К-сть", "Виконано", "Статус", "Створено"]
    return pd.DataFrame(rows, columns=columns)


def filter_dataframe(df, status="all"):
    """Залишає лише потрібні рядки: all — усі, pending — невиконані, done — виконані."""
    if status not in STATUS_FILTERS:
        raise TaskHubError(f"Невідомий фільтр '{status}'. Допустимо: {', '.join(STATUS_FILTERS)}.")
    if status == "pending":
        return df[~df["Виконано"]]
    if status == "done":
        return df[df["Виконано"]]
    return df


def stats(df):
    """Повертає (всього, виконано, залишилось) з урахуванням повторів."""
    total = int(df["К-сть"].sum())
    done = int(df.loc[df["Виконано"], "К-сть"].sum())
    return total, done, total - done


# ---------- QR-код ----------

def default_qr_text(df, created):
    """Текст для QR-коду: короткий підсумок і перші невиконані завдання."""
    total, done, pending = stats(df)
    lines = [
        "TaskHub — список завдань",
        f"Сформовано: {created}",
        f"Всього: {total}, виконано: {done}, залишилось: {pending}",
    ]
    todo = df[~df["Виконано"]].head(10)
    if not todo.empty:
        lines.append("Невиконані:")
        for _, row in todo.iterrows():
            count = f" ×{row['К-сть']}" if row["К-сть"] > 1 else ""
            lines.append(f"- {row['Завдання'][:60]}{count}")
    return "\n".join(lines)


def make_qr_image(data):
    """Створює QR-код (PIL-зображення) з тексту або посилання."""
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").get_image()


# ---------- Оформлення сторінок ----------

class TaskPDF(FPDF):
    """PDF-документ із фірмовою шапкою та нижнім колонтитулом на кожній сторінці."""

    def __init__(self, created):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.created = created
        self._register_fonts()
        self.set_margins(15, 15, 15)
        self.set_auto_page_break(auto=True, margin=20)
        self.set_title("TaskHub — список завдань")
        self.set_author("TaskHub")
        self.set_creator("TaskHub Printer")

    def _register_fonts(self):
        # стандартні шрифти PDF не мають кирилиці, тому підключаємо TTF
        regular = os.path.join(FONT_DIR, "DejaVuSans.ttf")
        bold = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
        for path in (regular, bold):
            if not os.path.exists(path):
                raise TaskHubError(f"Не знайдено шрифт {path}. Покладіть DejaVuSans у папку fonts/.")
        self.add_font("DejaVu", "", regular)
        self.add_font("DejaVu", "B", bold)

    def header(self):
        # синя смуга з назвою застосунку
        self.set_fill_color(*BLUE)
        self.rect(0, 0, self.w, 16, style="F")
        self.set_xy(15, 4)
        self.set_text_color(255, 255, 255)
        self.set_font("DejaVu", "B", 14)
        self.cell(90, 8, "TaskHub")
        self.set_font("DejaVu", "", 9)
        self.cell(0, 8, f"Сформовано: {self.created}", align="R")
        self.set_text_color(*DARK)
        self.set_y(24)

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(*BAR_BG)
        self.line(15, self.get_y(), self.w - 15, self.get_y())
        self.ln(2)
        self.set_font("DejaVu", "", 8)
        self.set_text_color(*GRAY)
        self.cell(90, 5, "TaskHub · сервіс Printer")
        self.cell(0, 5, f"Сторінка {self.page_no()} з {{nb}}", align="R")


# ---------- Сервіс ----------

class Printer:
    """
    Формує PDF зі списком завдань.

    title   — заголовок документа;
    qr_data — текст або посилання для QR-коду (None — автоматичний підсумок).
    """

    def __init__(self, title="Список завдань", qr_data=None):
        self.title = (title or "").strip() or "Список завдань"
        self.qr_data = (qr_data or "").strip() or None

    def build(self, tasks, status="all"):
        """Створює й повертає PDF-документ (об'єкт TaskPDF)."""
        created = datetime.now().strftime("%Y-%m-%d %H:%M")
        df_all = tasks_to_dataframe(tasks)
        df = filter_dataframe(df_all, status)

        pdf = TaskPDF(created)
        pdf.add_page()
        qr_text = self.qr_data or default_qr_text(df_all, created)
        self._draw_summary(pdf, df_all, status, qr_text)
        self._draw_table(pdf, df, empty_list=df_all.empty)
        return pdf

    def render(self, tasks, status="all"):
        """Повертає PDF як bytes (зручно для завантаження у вебзастосунку)."""
        return bytes(self.build(tasks, status).output())

    def save(self, tasks, path=None, status="all"):
        """Зберігає PDF у файл і повертає шлях до нього."""
        if not path:
            stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            path = os.path.join(EXPORT_DIR, f"tasks_{stamp}.pdf")
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        folder = os.path.dirname(os.path.abspath(path))
        try:
            os.makedirs(folder, exist_ok=True)
            self.build(tasks, status).output(path)
        except OSError as e:
            raise TaskHubError(f"Не вдалося зберегти PDF у {path}: {e}")
        return os.path.abspath(path)

    # --- частини документа ---

    def _draw_summary(self, pdf, df_all, status, qr_text):
        """Заголовок, статистика, індикатор виконання та QR-код праворуч."""
        top = pdf.get_y()
        qr_size = 38
        left_w = pdf.epw - qr_size - 6

        pdf.set_font("DejaVu", "B", 20)
        pdf.set_text_color(*DARK)
        pdf.multi_cell(left_w, 9, self.title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("DejaVu", "", 10)
        pdf.set_text_color(*GRAY)
        pdf.cell(left_w, 6, f"Фільтр: {STATUS_FILTERS[status]}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

        # три картки зі статистикою
        total, done, pending = stats(df_all)
        cards = [("Всього", total, BLUE), ("Виконано", done, GREEN), ("Залишилось", pending, ORANGE)]
        gap = 4
        card_w = (left_w - 2 * gap) / 3
        y = pdf.get_y()
        for i, (label, value, color) in enumerate(cards):
            x = pdf.l_margin + i * (card_w + gap)
            pdf.set_fill_color(*LIGHT)
            pdf.rect(x, y, card_w, 18, style="F", round_corners=True, corner_radius=2)
            pdf.set_fill_color(*color)
            pdf.rect(x, y, 1.5, 18, style="F")
            pdf.set_xy(x + 4, y + 2)
            pdf.set_font("DejaVu", "", 8)
            pdf.set_text_color(*GRAY)
            pdf.cell(card_w - 6, 5, label)
            pdf.set_xy(x + 4, y + 7)
            pdf.set_font("DejaVu", "B", 16)
            pdf.set_text_color(*color)
            pdf.cell(card_w - 6, 9, str(value))

        # індикатор виконання
        y += 22
        share = done / total if total else 0
        pdf.set_fill_color(*BAR_BG)
        pdf.rect(pdf.l_margin, y, left_w, 4, style="F", round_corners=True, corner_radius=2)
        if share > 0:
            pdf.set_fill_color(*GREEN)
            pdf.rect(pdf.l_margin, y, max(left_w * share, 4), 4, style="F",
                     round_corners=True, corner_radius=2)
        pdf.set_xy(pdf.l_margin, y + 5)
        pdf.set_font("DejaVu", "", 9)
        pdf.set_text_color(*GRAY)
        pdf.cell(left_w, 5, f"Виконано {round(share * 100)}%")

        # QR-код у правому верхньому куті
        qr_x = pdf.l_margin + pdf.epw - qr_size
        pdf.image(make_qr_image(qr_text), x=qr_x, y=top, w=qr_size, h=qr_size)
        pdf.set_xy(qr_x - 4, top + qr_size + 1)
        pdf.set_font("DejaVu", "", 7)
        pdf.cell(qr_size + 8, 4, "Скануйте QR-код", align="C")

        pdf.set_y(max(y + 14, top + qr_size + 10))

    def _draw_table(self, pdf, df, empty_list):
        """Таблиця завдань; статус виділено кольором, виконані — сірим текстом."""
        pdf.set_font("DejaVu", "B", 12)
        pdf.set_text_color(*DARK)
        pdf.cell(0, 8, f"Завдання ({len(df)})", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

        if df.empty:
            pdf.set_font("DejaVu", "", 11)
            pdf.set_text_color(*GRAY)
            message = "Список завдань порожній." if empty_list else "Немає завдань за обраним фільтром."
            pdf.cell(0, 10, message)
            return

        pdf.set_font("DejaVu", "", 9)
        pdf.set_fill_color(255, 255, 255)
        headings = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=BLUE)
        with pdf.table(
            col_widths=(10, 84, 14, 32, 40),
            text_align=("CENTER", "LEFT", "CENTER", "LEFT", "CENTER"),
            headings_style=headings,
            borders_layout="NONE",
            line_height=6,
            padding=1.5,
        ) as table:
            header = table.row()
            for name in ("№", "Завдання", "К-сть", "Статус", "Створено"):
                header.cell(name)

            for n, (_, task) in enumerate(df.iterrows()):
                done = task["Виконано"]
                fill = LIGHT if n % 2 else (255, 255, 255)  # «зебра» для читабельності
                text_style = FontFace(color=GRAY if done else DARK, fill_color=fill)
                status_style = FontFace(emphasis="BOLD", color=GREEN if done else ORANGE,
                                        fill_color=fill)
                row = table.row()
                row.cell(str(task["№"]), style=text_style)
                row.cell(task["Завдання"], style=text_style)
                row.cell(str(task["К-сть"]), style=text_style)
                row.cell(("✔ " if done else "○ ") + task["Статус"], style=status_style)
                row.cell(task["Створено"], style=text_style)
