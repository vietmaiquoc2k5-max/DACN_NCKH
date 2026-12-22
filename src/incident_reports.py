"""Vietnamese incident reports from the exact set of filtered event records."""
from datetime import datetime
from io import BytesIO
from pathlib import Path
import os
import re
from threading import Lock
from xml.sax.saxutils import escape

from src.ui_state import format_display_timestamp

STATUS = {"UNREAD": "Chờ xử lý", "RECEIVED": "Đã tiếp nhận", "ACKNOWLEDGED": "Đã xác nhận", "DISMISSED": "Đã bỏ qua"}
HEADERS = ["Hồ sơ", "Bản ghi", "Thời điểm", "Camera", "Loại", "Độ tin cậy", "Trạng thái", "Ghi chú"]
FONT_LOCK = Lock()


def clean(value):
    return re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", str(value or ""))


def rows(events):
    for e in events:
        yield [e.get("incident_id") or e["id"], e["id"],
               format_display_timestamp(e.get("event_confirmed_at") or e.get("timestamp")),
               clean(e["camera_name"]), clean(e["label"]), float(e.get("confidence") or 0),
               STATUS.get(e["status"], e["status"]), clean(e.get("operator_note"))]


def summary(events):
    incidents = {e.get("incident_id") or e["id"] for e in events}
    pending = {e.get("incident_id") or e["id"] for e in events if e["status"] in ("UNREAD", "RECEIVED")}
    return f"{len(incidents)} hồ sơ   /   {len(events)} bản ghi   /   {len(pending)} hồ sơ chờ xử lý"


def excel_report(events, filters):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook()
    sheet = book.active
    sheet.title = "Sự kiện"
    sheet.sheet_view.showGridLines = False
    for i, text in enumerate(["FIREWATCH   /   BÁO CÁO SỰ CỐ", summary(events), clean(filters)], 1):
        sheet.merge_cells(start_row=i, start_column=1, end_row=i, end_column=8)
        cell = sheet.cell(i, 1, text)
        cell.data_type = "s"
        cell.font = Font(bold=i == 1, color="FFFFFF", size=14 if i == 1 else 11)
        cell.fill = PatternFill("solid", fgColor="142940")
        sheet.row_dimensions[i].height = 26
    sheet.append(HEADERS)
    for cell in sheet[4]:
        cell.fill = PatternFill("solid", fgColor="126486")
        cell.font = Font(bold=True, color="FFFFFF")
    for i, record in enumerate(rows(events), 5):
        for j, value in enumerate(record, 1):
            cell = sheet.cell(i, j, value)
            if isinstance(value, str):
                cell.data_type = "s"
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if i % 2:
                cell.fill = PatternFill("solid", fgColor="EAF3FA")
        sheet.cell(i, 6).number_format = "0.0%"
    for i, width in enumerate([12, 12, 29, 24, 18, 14, 20, 50], 1):
        sheet.column_dimensions[get_column_letter(i)].width = width
    sheet.freeze_panes = "C5"
    sheet.auto_filter.ref = f"A4:H{sheet.max_row}"
    result = BytesIO()
    book.save(result)
    return result.getvalue()


def incident_counts(events, monthly=False):
    """Count each real incident once using Vietnam local dates."""
    groups = {}
    for event in events:
        if event.get("is_demo") or "DEMO" in str(event.get("label", "")).upper():
            continue
        key = event.get("incident_id") or event["id"]
        group = groups.setdefault(key, [event, False, False])
        if event["id"] < group[0]["id"]:
            group[0] = event
        group[1] |= event.get("status") == "DISMISSED"
        group[2] |= "FIRE" in event["label"].upper() or "LỬA" in event["label"].upper()
    totals = {}
    for event, dismissed, fire in groups.values():
        stamp = format_display_timestamp(event.get("event_confirmed_at") or event.get("timestamp"))
        try:
            date = datetime.strptime(stamp[-10:], "%d/%m/%Y")
        except ValueError:
            continue
        period = date.strftime("%Y-%m" if monthly else "%Y-%m-%d")
        counts = totals.setdefault(period, {"Cháy": 0, "Khói": 0, "Báo giả": 0})
        counts["Báo giả" if dismissed else "Cháy" if fire else "Khói"] += 1
    return dict(sorted(totals.items()))


def with_handlers(events, db_path):
    import sqlite3
    from contextlib import closing
    keys = list({e.get("incident_id") or e["id"] for e in events})
    if not keys:
        return []
    with closing(sqlite3.connect(db_path)) as db:
        people = dict(db.execute("""
            SELECT incident_id,decision_by FROM two_level_incidents
            WHERE incident_id IN (""" + ",".join("?" for _ in keys) + ")", keys))
    return [dict(e, decision_by=people.get(e.get("incident_id") or e["id"])) for e in events]


def _thumbnail(event, folder):
    from PIL import Image as PILImage
    from reportlab.platypus import Image
    try:
        path = Path(event.get("image_path") or "").resolve()
        if not path.is_relative_to(Path(folder).resolve()) or not path.is_file():
            return "Thiếu ảnh"
        with PILImage.open(path) as photo:
            if photo.width * photo.height > 25000000:
                return "Ảnh quá lớn"
            photo.thumbnail((320, 200))
            data = BytesIO()
            photo.convert("RGB").save(data, "JPEG", quality=83)
            data.seek(0)
            return Image(data, width=105, height=70, kind="proportional")
    except (OSError, ValueError, RuntimeError, PILImage.DecompressionBombError):
        return "Lỗi ảnh"


def pdf_report(events, filters, folder="alerts"):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

    font = "FireWatchVN"
    with FONT_LOCK:
        if font not in pdfmetrics.getRegisteredFontNames():
            paths = [Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts/arial.ttf",
                     Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
            path = next((p for p in paths if p.is_file()), None)
            if not path:
                raise ValueError("Cần phông chữ Arial hoặc DejaVu Sans để xuất PDF tiếng Việt.")
            pdfmetrics.registerFont(TTFont(font, str(path)))
    result = BytesIO()
    doc = SimpleDocTemplate(result, pagesize=landscape(A4), title="FireWatch - Báo cáo sự cố",
                            leftMargin=30, rightMargin=30, topMargin=32, bottomMargin=42)
    style = ParagraphStyle("normal", fontName=font, fontSize=9, leading=13, textColor=colors.HexColor("#162D43"))
    title = ParagraphStyle("title", parent=style, fontSize=19, leading=27, spaceAfter=6)
    heading = ParagraphStyle("heading", parent=style, textColor=colors.white)
    body = [Paragraph("FIREWATCH  /  BÁO CÁO SỰ CỐ", title), Paragraph(summary(events), style),
            Paragraph(escape(clean(filters)), style), Spacer(1, 14)]
    data = [[Paragraph(h, heading) for h in HEADERS[:7] + ["Vị trí / Người xử lý / Ghi chú", "Ảnh"]]]
    for event, row in zip(events, rows(events)):
        location = " · ".join(dict.fromkeys(clean(event.get(k)) for k in
                              ("detection_floor", "detection_area", "zone_name") if event.get(k)))
        actor = event.get("decision_by")
        if actor == "system":
            actor = "Hệ thống tự nâng cấp"
        if event.get("received_by") and event["received_by"] != actor:
            actor = "\n".join(filter(None, (actor, "Tiếp nhận · " + event["received_by"])))
        row[7] = "\n".join(filter(None, (location or "Chưa rõ vị trí", actor or "Chưa rõ người xử lý",
                                         event.get("dismissal_reason"), row[7])))
        if event.get("is_demo"):
            row[4] = "[DIỄN TẬP] " + row[4]
        row[5] = f"{row[5]:.1%}"
        data.append([Paragraph(escape(str(v)).replace("\n", "<br/>"), style) for v in row] + [_thumbnail(event, folder)])
    table = LongTable(data, colWidths=[42, 44, 94, 68, 67, 60, 80, 197, 122], repeatRows=1, splitInRow=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#126486")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EAF3FA")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    stamp = datetime.now().strftime("%d/%m/%Y %H:%M")

    def footer(canvas, page):
        canvas.setFont(font, 9)
        canvas.drawString(36, 22, "FireWatch   /   " + stamp)
        canvas.drawRightString(804, 22, f"Trang {page.page}")

    doc.build(body + [table], onFirstPage=footer, onLaterPages=footer)
    return result.getvalue()

