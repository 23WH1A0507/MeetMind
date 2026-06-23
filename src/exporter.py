"""
Export meeting reports to PDF and TXT formats.
"""

import os
import json
from datetime import datetime
from pathlib import Path


EXPORTS_DIR = "exports"
os.makedirs(EXPORTS_DIR, exist_ok=True)


def _format_txt(title: str, transcript: str, analysis: dict) -> str:
    """Format meeting data as plain text report."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    summary = analysis.get("summary", "N/A")
    if isinstance(summary, list):
        summary = "\n".join(summary)
    lines = [
        f"{'='*60}",
        f"  MEETING INTELLIGENCE REPORT",
        f"  {title}",
        f"  Generated: {now}",
        f"{'='*60}",
        "",
        "SUMMARY",
        "-" * 40,
        summary,
        "",
        "ACTION ITEMS",
        "-" * 40,
    ]

    for i, item in enumerate(analysis.get("action_items", []), 1):
        if isinstance(item, dict):
            lines.append(f"{i}. {item.get('task', item)}")
            lines.append(f"   Owner: {item.get('owner', 'TBD')}")
            lines.append(f"   Deadline: {item.get('deadline', 'TBD')}")
        else:
            lines.append(f"{i}. {item}")
        lines.append("")

    lines += [
        "KEY DECISIONS",
        "-" * 40,
    ]
    for d in analysis.get("key_decisions", []):
        lines.append(f"• {d}")

    lines += [
        "",
        "OPEN QUESTIONS & FOLLOW-UPS",
        "-" * 40,
    ]
    for q in analysis.get("open_questions", []):
        lines.append(f"? {q}")

    lines += [
        "",
        "MEETING TONE",
        "-" * 40,
        analysis.get("meeting_tone", "N/A"),
        "",
        "FULL TRANSCRIPT",
        "=" * 60,
        transcript or "N/A",
    ]

    return "\n".join(lines)


def export_txt(title: str, transcript: str, analysis: dict) -> str:
    """Export report as TXT. Returns file path."""
    content = _format_txt(title, transcript, analysis)
    safe_title = "".join(c if c.isalnum() or c in " _-" else "_" for c in title)
    path = os.path.join(EXPORTS_DIR, f"{safe_title}_report.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def export_pdf(title: str, transcript: str, analysis: dict) -> str:
    """Export report as PDF. Returns file path."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
        )
        from reportlab.lib.enums import TA_LEFT, TA_CENTER
    except ImportError:
        # Fallback to TXT if reportlab not installed
        print("[Exporter] reportlab not installed, falling back to TXT")
        return export_txt(title, transcript, analysis)

    safe_title = "".join(c if c.isalnum() or c in " _-" else "_" for c in title)
    path = os.path.join(EXPORTS_DIR, f"{safe_title}_report.pdf")

    doc = SimpleDocTemplate(
        path,
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    ACCENT = colors.HexColor("#6C63FF")
    DARK = colors.HexColor("#0D0F14")
    MUTED = colors.HexColor("#7B8096")

    title_style = ParagraphStyle("Title",
        fontSize=22, fontName="Helvetica-Bold",
        textColor=ACCENT, spaceAfter=4, alignment=TA_CENTER)

    sub_style = ParagraphStyle("Sub",
        fontSize=10, fontName="Helvetica",
        textColor=MUTED, spaceAfter=16, alignment=TA_CENTER)

    h2_style = ParagraphStyle("H2",
        fontSize=13, fontName="Helvetica-Bold",
        textColor=DARK, spaceBefore=16, spaceAfter=6)

    body_style = ParagraphStyle("Body",
        fontSize=10, fontName="Helvetica",
        textColor=colors.HexColor("#333333"),
        leading=16, spaceAfter=4)

    story = []
    now = datetime.now().strftime("%B %d, %Y at %H:%M")

    story.append(Paragraph("🧠 MeetMind — Meeting Report", title_style))
    story.append(Paragraph(f"{title} · {now}", sub_style))
    story.append(HRFlowable(width="100%", thickness=1, color=ACCENT))
    story.append(Spacer(1, 12))

    # Summary
    story.append(Paragraph("Meeting Summary", h2_style))
    summary = analysis.get("summary", "N/A")
    if isinstance(summary, list):
        summary = "\n".join(summary)
    for line in summary.split("\n"):
        line = line.strip()
        if line:
            story.append(Paragraph(line, body_style))
    story.append(Spacer(1, 8))

    # Action Items
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
    story.append(Paragraph("Action Items", h2_style))
    actions = analysis.get("action_items", [])
    if actions:
        data = [["#", "Task", "Owner", "Deadline"]]
        for i, item in enumerate(actions, 1):
            if isinstance(item, dict):
                data.append([
                    str(i),
                    item.get("task", ""),
                    item.get("owner", "TBD"),
                    item.get("deadline", "TBD")
                ])
            else:
                data.append([str(i), str(item), "TBD", "TBD"])

        t = Table(data, colWidths=[1*cm, 9*cm, 3*cm, 3.5*cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5ff")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("No action items identified.", body_style))
    story.append(Spacer(1, 8))

    # Key Decisions
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
    story.append(Paragraph("Key Decisions", h2_style))
    for d in analysis.get("key_decisions", []):
        story.append(Paragraph(f"✅ {d}", body_style))

    # Open Questions
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
    story.append(Paragraph("Open Questions & Follow-ups", h2_style))
    for q in analysis.get("open_questions", []):
        story.append(Paragraph(f"❓ {q}", body_style))

    # Meeting Tone
    if analysis.get("meeting_tone"):
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
        story.append(Paragraph("Meeting Tone", h2_style))
        story.append(Paragraph(analysis["meeting_tone"], body_style))

    # Transcript
    story.append(HRFlowable(width="100%", thickness=1, color=ACCENT))
    story.append(Paragraph("Full Transcript", h2_style))
    if transcript:
        # Chunk transcript to avoid huge paragraphs
        words = transcript.split()
        chunks = [" ".join(words[i:i+100]) for i in range(0, len(words), 100)]
        for chunk in chunks:
            story.append(Paragraph(chunk, body_style))
    else:
        story.append(Paragraph("N/A", body_style))

    doc.build(story)
    return path
