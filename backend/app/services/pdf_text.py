"""Arabic in the PDFs (work order, KPI report, QR labels).

ReportLab writes the characters it is given, left to right, with the font it is given. Arabic needs three things more:
a font with Arabic letters (IBM Plex Sans Arabic, SIL Open Font License, in app/fonts; it has the Latin letters too),
the joined letter forms (arabic_reshaper) and right-to-left order (python-bidi). The order is applied line by line
AFTER the text is wrapped, so a long Arabic text keeps its lines in reading order.

English PDFs are unchanged: Helvetica, as before. The Arabic font is used for a document in Arabic and for any text
that contains Arabic letters (an Arabic asset name in an English report or on a label)."""

from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape

import arabic_reshaper
from bidi.algorithm import get_display  # the reference algorithm: it also mirrors brackets in right-to-left text
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
AR_FONT, AR_BOLD = "PlantPulseArabic", "PlantPulseArabic-Bold"

pdfmetrics.registerFont(TTFont(AR_FONT, str(FONT_DIR / "IBMPlexSansArabic-Regular.ttf")))
pdfmetrics.registerFont(TTFont(AR_BOLD, str(FONT_DIR / "IBMPlexSansArabic-Bold.ttf")))
pdfmetrics.registerFontFamily(AR_FONT, normal=AR_FONT, bold=AR_BOLD, italic=AR_FONT, boldItalic=AR_BOLD)

_RTL = re.compile("[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]")
_STRONG = re.compile("[A-Za-z\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]")
# A run of Latin words, numbers, codes and dates ("Demo Plant (sample data)", "PTW-5521", "2026-12-06 08:00").
_LTR_TOKEN = re.compile(r"\(?[0-9A-Za-z](?:[0-9A-Za-z ()\[\]&'.,/:_+-]*[0-9A-Za-z)\]])?")
_reshaper = arabic_reshaper.ArabicReshaper({"delete_harakat": False, "support_ligatures": True})
_base = getSampleStyleSheet()


def has_rtl(text: str) -> bool:
    return bool(_RTL.search(text))


def starts_rtl(text: str) -> bool:
    """Whether the first letter of the text is Arabic (an Arabic sentence), not Latin (an English one with a name)."""
    m = _STRONG.search(text)
    return bool(m and _RTL.match(m.group(0)))


def font_for(text: str, lang: str, bold: bool = False) -> str:
    """The Arabic font for an Arabic document or an Arabic text; Helvetica otherwise (English PDFs stay as they were)."""
    if lang == "ar" or has_rtl(text):
        return AR_BOLD if bold else AR_FONT
    return "Helvetica-Bold" if bold else "Helvetica"


def shaped(text: str) -> str:
    """Joined Arabic letter forms, still in reading order: what a line is measured with."""
    return _reshaper.reshape(text) if has_rtl(text) else text


def visual(line: str, rtl_base: bool | None = None) -> str:
    """One line as it is drawn: joined letters, right-to-left runs reversed (numbers and Latin words keep their order)."""
    if not has_rtl(line):
        return line
    if rtl_base is None:
        rtl_base = starts_rtl(line)
    # Each run of Latin words, codes, dates and times is embedded left-to-right, so "2026-12-06", "WO-2026-00123" or
    # "Demo Plant (sample data)" next to Arabic words is never split and drawn backwards.
    embedded = _LTR_TOKEN.sub(_embed, _reshaper.reshape(line))
    return get_display(embedded, base_dir="R" if rtl_base else "L").replace("\u202a", "").replace("\u202c", "")


def _embed(m: re.Match[str]) -> str:
    """One Latin run embedded left-to-right; a bracket that only opens or only closes it stays outside, so the pair
    is mirrored together ("تمت المحاذاة (Alignment) بنجاح")."""
    t, pre, post = m.group(0), "", ""
    if t.startswith("(") and ")" not in t[1:]:
        pre, t = "(", t[1:]
    while t.endswith(")") and t.count(")") > t.count("("):
        post, t = ")" + post, t[:-1]
    return f"{pre}\u202a{t}\u202c{post}"


def wrap(text: str, font: str, size: float, width: float) -> list[str]:
    """Logical lines (reading order) that fit `width` once shaped; a word longer than the line is cut."""
    lines: list[str] = []
    for part in str(text).split("\n"):
        cur = ""
        for w in part.split():
            trial = f"{cur} {w}".strip()
            if stringWidth(shaped(trial), font, size) <= width:
                cur = trial
                continue
            if cur:
                lines.append(cur)
            cur = w
            while len(cur) > 1 and stringWidth(shaped(cur), font, size) > width:
                cut = len(cur) - 1
                while cut > 1 and stringWidth(shaped(cur[:cut]), font, size) > width:
                    cut -= 1
                lines.append(cur[:cut])
                cur = cur[cut:]
        lines.append(cur)
    return lines


class Styles:
    """Paragraph styles of one document: Helvetica in English, the Arabic font and right alignment in Arabic."""

    def __init__(self, lang: str):
        self.lang = lang
        self.rtl = lang == "ar"
        align = TA_RIGHT if self.rtl else TA_LEFT

        def mk(name: str, parent: str, bold: bool = False, **kw: object) -> ParagraphStyle:
            return ParagraphStyle(name + lang, parent=_base[parent], fontName=font_for("", lang, bold), alignment=align, **kw)

        self.body = mk("PPBody", "BodyText")
        self.head = mk("PPHead", "BodyText", bold=True, textColor="#ffffff")
        self.h2 = mk("PPH2", "Heading2", bold=True)
        self.title = ParagraphStyle("PPTitle" + lang, parent=_base["Title"], fontName=font_for("", lang, True))

    def p(self, text: object, width: float, style: ParagraphStyle | None = None) -> Paragraph:
        """A paragraph `width` points wide. Text with Arabic letters is wrapped here and each line put in drawing
        order; other text is left to ReportLab, as before."""
        st = style or self.body
        s = "" if text is None else str(text)
        if not has_rtl(s):
            if st.fontName.startswith("Helvetica") or not s:
                return Paragraph(escape(s), st)
        font = font_for(s, self.lang, st.fontName in (AR_BOLD, "Helvetica-Bold"))
        if font != st.fontName:
            st = ParagraphStyle(st.name + "-ar", parent=st, fontName=font)
        rtl = self.rtl or starts_rtl(s)
        if rtl and not self.rtl:
            st = ParagraphStyle(st.name + "-r", parent=st, alignment=TA_RIGHT)
        lines = wrap(s, font, st.fontSize, max(width - 1, 10))
        return Paragraph("<br/>".join(escape(visual(x, rtl)) for x in lines), st)
