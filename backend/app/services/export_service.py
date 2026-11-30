"""Convert generated notes into downloadable PDF or Markdown files."""

from dataclasses import dataclass
from html import escape
from io import BytesIO
import re

from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


class NotesExportError(RuntimeError):
    """Raised when a requested notes export cannot be produced."""


@dataclass(frozen=True)
class ExportedNotes:
    """In-memory file returned by the export service."""

    content: bytes
    media_type: str
    filename: str


def export_notes(content: str, export_format: str) -> ExportedNotes:
    """Export trusted, request-validated notes without persisting user content."""

    if export_format == "markdown":
        return ExportedNotes(
            content=content.encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            filename="ml-study-notes.md",
        )
    if export_format == "pdf":
        return ExportedNotes(
            content=_build_pdf(content),
            media_type="application/pdf",
            filename="ml-study-notes.pdf",
        )
    raise NotesExportError(f"Unsupported export format: {export_format}")


def _build_pdf(content: str) -> bytes:
    """Render Markdown-like notes as a clean, paginated PDF."""

    buffer = BytesIO()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NotesTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        leading=22,
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "NotesHeading",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "NotesBody",
        parent=styles["BodyText"],
        alignment=TA_LEFT,
        fontSize=10,
        leading=14,
        spaceAfter=5,
    )
    bullet_style = ParagraphStyle(
        "NotesBullet",
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
    )
    formula_style = ParagraphStyle(
        "NotesFormula",
        parent=body_style,
        fontName="Courier",
        backColor="#F0F9FF",
        borderColor="#BAE6FD",
        borderWidth=0.5,
        borderPadding=6,
        spaceBefore=5,
        spaceAfter=8,
    )

    story = []
    lines = content.splitlines()
    index = 0
    while index < len(lines):
        raw_line = lines[index]
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 4))
        elif re.fullmatch(r"[-*_]{3,}", line):
            story.append(Spacer(1, 8))
        elif line.startswith("```mermaid"):
            diagram_lines = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                diagram_lines.append(lines[index])
                index += 1
            diagram_text = escape("\n".join(diagram_lines))
            story.append(Paragraph(f"<b>Learning diagram</b><br/>{diagram_text.replace(chr(10), '<br/>')}", formula_style))
        elif line == "$$":
            # Standalone delimiters are consumed by the block parser, never rendered.
            pass
        elif line.startswith("$$"):
            if line.endswith("$$") and len(line) > 4:
                formula_lines = [line[2:-2].strip()]
            else:
                formula_lines = [line[2:].strip()]
                index += 1
                while index < len(lines) and "$$" not in lines[index]:
                    formula_lines.append(lines[index].strip())
                    index += 1
                if index < len(lines):
                    formula_lines.append(lines[index].replace("$$", "").strip())
            formula = _inline_markdown(" ".join(part for part in formula_lines if part))
            if formula:
                story.append(Paragraph(formula, formula_style))
        elif line.startswith(("\\(", "\\[")) or line.endswith(("\\)", "\\]")):
            formula = line
            for delimiter in ("\\(", "\\)", "\\[", "\\]"):
                formula = formula.replace(delimiter, "")
            formula = _inline_markdown(formula.strip())
            if formula:
                story.append(Paragraph(formula, formula_style))
        elif _is_table_start(lines, index):
            table_lines = []
            while index < len(lines) and "|" in lines[index]:
                table_lines.append(lines[index])
                index += 1
            story.append(_markdown_table(table_lines, body_style))
            index -= 1
        elif line.startswith("# "):
            story.append(Paragraph(_inline_markdown(line[2:]), title_style))
        elif line.startswith("## ") or line.startswith("### "):
            story.append(Paragraph(_inline_markdown(line.lstrip("# ")), heading_style))
        elif line.startswith(("- ", "* ")):
            items = []
            while index < len(lines) and lines[index].strip().startswith(("- ", "* ")):
                items.append(ListItem(Paragraph(_inline_markdown(lines[index].strip()[2:]), body_style)))
                index += 1
            story.append(ListFlowable(items, bulletType="bullet", leftIndent=18))
            index -= 1
        elif _numbered_item(line):
            items = []
            while index < len(lines) and _numbered_item(lines[index].strip()):
                items.append(ListItem(Paragraph(_inline_markdown(lines[index].strip().split(".", 1)[1].strip()), body_style)))
                index += 1
            story.append(ListFlowable(items, bulletType="1", leftIndent=18))
            index -= 1
        else:
            story.append(Paragraph(_inline_markdown(line), body_style))
        index += 1

    if not story:
        raise NotesExportError("Cannot export empty notes.")

    try:
        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
            title="ML Study Notes",
        )
        document.build(story)
    except Exception as exc:
        raise NotesExportError("PDF export could not be created.") from exc
    return buffer.getvalue()


def _is_table_start(lines: list[str], index: int) -> bool:
    return index + 1 < len(lines) and "|" in lines[index] and set(lines[index + 1].strip()) <= set("|-: ")


def _markdown_table(lines: list[str], body_style: ParagraphStyle) -> Table:
    rows = []
    for line in (lines[0], *lines[2:]):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows.append([Paragraph(_inline_markdown(cell), body_style) for cell in cells])
    width = (A4[0] - 36 * mm) / max(len(rows[0]), 1)
    table = Table(rows, colWidths=[width] * len(rows[0]), repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, "#CBD5E1"),
        ("BACKGROUND", (0, 0), (-1, 0), "#E0F2FE"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def _numbered_item(line: str) -> bool:
    return len(line) > 2 and line[0].isdigit() and "." in line[:4]


def _inline_markdown(value: str) -> str:
    """Safely convert small Markdown and common LaTex to ReportLab markup/text."""
    import re

    text = _normalize_pdf_text(value)
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*(.+?)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"\\(?:\[|\]|\(|\)|\$)", "", text)
    text = text.replace("$$", "").replace("$", "")
    text = re.sub(r"\\frac\{([^{}]+)\}\{((?:[^{}]|\{[^{}]*\})+)\}", r"(\1)/(\2)", text)
    text = re.sub(r"\\text\{([^{}]+)\}", r"\1", text)
    text = re.sub(r"\\mathbf\{([^{}]+)\}", r"<b>\1</b>", text)
    text = text.replace("\\left", "").replace("\\right", "").replace("\\top", "T")
    text = re.sub(r"\\([a-zA-Z]+)", lambda match: {"sigma": "sigma", "theta": "theta", "mu": "mu", "sum": "sum", "times": "x", "log": "log"}.get(match.group(1), match.group(1)), text)
    text = re.sub(r"([A-Za-z0-9)])_\{?([A-Za-z0-9]+)\}?", r"\1<sub>\2</sub>", text)
    text = re.sub(r"([A-Za-z0-9)])\^\{?([A-Za-z0-9+-]+)\}?", r"\1<super>\2</super>", text)
    return text


def _normalize_pdf_text(value: str) -> str:
    """Normalize unsupported ReportLab glyphs before Markdown/LaTeX processing."""
    return (value.replace("\u2011", "-").replace("\u2010", "-").replace("\u2013", "-")
        .replace("\u2014", "-").replace("\u2212", "-").replace("\u00a0", " ")
        .replace("σ", "sigma").replace("θ", "theta").replace("μ", "mu")
        .replace("Σ", "sum").replace("×", "x").replace("·", "."))
