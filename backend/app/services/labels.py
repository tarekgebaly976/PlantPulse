"""QR label sheets: A4 with 24 labels (3 columns × 8 rows of 70 × 37 mm, no page margin), the common
self-adhesive sheet. Each label: the QR code the in-app scanner reads, the code in bold, the name, one sub-line."""

import io
import re
from dataclasses import dataclass
from datetime import datetime

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from app.services import pdf_text

COLS, ROWS = 3, 8
LABEL_W, LABEL_H = 70 * mm, 37 * mm
PER_SHEET = COLS * ROWS
MAX_LABELS = 100 * PER_SHEET  # 100 sheets per print run
PAD = 2.5 * mm
QR_SIZE = LABEL_H - 2 * PAD


@dataclass
class Label:
    payload: str  # what the QR holds, e.g. "cmms:asset:<token>"
    code: str
    name: str
    sub: str = ""


def _fit(text: str, font: str, size: float, width: float, max_lines: int) -> list[str]:
    """Word wrap (reading order); the last line is cut with an ellipsis if the text does not fit."""
    lines = [x for x in pdf_text.wrap(text, font, size, width) if x] if text.strip() else []
    if len(lines) > max_lines:
        last = lines[max_lines - 1]
        while last and stringWidth(pdf_text.shaped(last + "…"), font, size) > width:
            last = last[:-1]
        lines = lines[: max_lines - 1] + [last.rstrip() + "…"]
    return lines


def _tail(text: str, font: str, size: float, width: float) -> str:
    """One line keeping the END of the text (e.g. the most specific part of a location path)."""
    if stringWidth(pdf_text.shaped(text), font, size) <= width:
        return text
    while text and stringWidth(pdf_text.shaped("…" + text), font, size) > width:
        text = text[1:]
    return "…" + text.lstrip()


def _draw(c: Canvas, line: str, font: str, size: float, x: float, y: float, width: float) -> None:
    """Text that starts in Latin from the left of the text area; Arabic from its right; both in drawing order."""
    c.setFont(font, size)
    if pdf_text.starts_rtl(line):
        c.drawRightString(x + width, y, pdf_text.visual(line))
    elif pdf_text.has_rtl(line):
        c.drawString(x, y, pdf_text.visual(line))
    else:
        c.drawString(x, y, line)


def file_name(subject: str) -> str:
    """A different name for every download (subject + time), so phones never open an older copy of the file."""
    safe = re.sub(r"[^A-Za-z0-9_-]+", "-", subject).strip("-")[:40] or "labels"
    return f"QR_labels_{safe}_{datetime.now():%Y%m%d-%H%M%S}.pdf"


def sheet_pdf(labels: list[Label], skip: int = 0, title: str = "QR labels") -> bytes:
    """`skip` leaves the first positions of the first sheet empty (a partly used sheet)."""
    buf = io.BytesIO()
    c = Canvas(buf, pagesize=A4)
    c.setTitle(title)
    page_w, page_h = A4
    left = (page_w - COLS * LABEL_W) / 2
    top = page_h - (page_h - ROWS * LABEL_H) / 2
    text_x0 = PAD + QR_SIZE + 2 * mm
    text_w = LABEL_W - text_x0 - PAD
    slot = skip % PER_SHEET
    for lab in labels:
        if slot == PER_SHEET:
            c.showPage()
            slot = 0
        col, row = slot % COLS, slot // COLS
        x, y = left + col * LABEL_W, top - (row + 1) * LABEL_H
        qr = QrCodeWidget(lab.payload, barLevel="M")
        bx0, by0, bx1, by1 = qr.getBounds()
        d = Drawing(QR_SIZE, QR_SIZE, transform=[QR_SIZE / (bx1 - bx0), 0, 0, QR_SIZE / (by1 - by0), 0, 0])
        d.add(qr)
        renderPDF.draw(d, c, x + PAD, y + PAD)
        ty = y + LABEL_H - PAD - 9
        tx = x + text_x0
        bold = pdf_text.font_for(lab.code, "en", bold=True)
        code_lines = _fit(lab.code, bold, 9, text_w, 2)
        for line in code_lines:
            _draw(c, line, bold, 9, tx, ty, text_w)
            ty -= 10.5
        ty -= 1
        reg = pdf_text.font_for(lab.name, "en")
        for line in _fit(lab.name, reg, 7.5, text_w, 5 - len(code_lines)):
            _draw(c, line, reg, 7.5, tx, ty, text_w)
            ty -= 8.8
        if lab.sub:
            reg = pdf_text.font_for(lab.sub, "en")
            c.setFillGray(0.35)
            _draw(c, _tail(lab.sub, reg, 6.5, text_w), reg, 6.5, tx, y + PAD + 1, text_w)
            c.setFillGray(0)
        slot += 1
    if not labels:
        c.setFont("Helvetica", 12)
        c.drawString(30 * mm, page_h - 30 * mm, "No labels match the selection.")
    c.showPage()
    c.save()
    return buf.getvalue()
