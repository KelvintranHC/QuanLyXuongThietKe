from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_safe
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .access import Role, role_for, scoped_orders
from .audit import record
from .models import AuditEntry, Order, OrderLine
from .workflow import format_vnd

FONT = "XuongNetSans"
pdfmetrics.registerFont(TTFont(FONT, str(Path(__file__).with_name("fonts") / "DejaVuSans.ttf")))

MAROON = HexColor("#7b2d46")
TEXT = HexColor("#242322")
MUTED = HexColor("#635e5a")
BORDER = HexColor("#e6e1dc")
BODY = ParagraphStyle("Body", fontName=FONT, fontSize=10, leading=15, textColor=TEXT)
MONEY = ParagraphStyle("Money", parent=BODY, alignment=TA_RIGHT)
HEADING = ParagraphStyle("Heading", parent=BODY, fontSize=24, leading=30, textColor=MAROON)
CAPTION = ParagraphStyle("Caption", parent=BODY, fontSize=9, leading=13, textColor=MUTED)
TABLE_HEADING = ParagraphStyle("TableHeading", parent=BODY, textColor=white)
LOOKUP_HEADING = ParagraphStyle("LookupHeading", parent=BODY, fontSize=12, leading=17, textColor=MAROON)


def paragraph(value, style=BODY):
    return Paragraph(escape(str(value)).replace("\n", "<br/>"), style)


def money(amount):
    return paragraph(format_vnd(amount) if amount is not None else "—", MONEY)


def invoice_lookup_panel(order, lookup_url, width):
    link = Paragraph(f'<link href={quoteattr(lookup_url)} color="#7b2d46"><u>{escape(lookup_url)}</u></link>', BODY)
    panel = Table([[[
        paragraph("Tra cứu đơn hàng", LOOKUP_HEADING),
        link,
        paragraph(f"Mở đường dẫn và nhập mã {order.code} cùng số điện thoại đặt hàng để xem tiến độ.", CAPTION),
    ]]], colWidths=[width])
    panel.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#faf6f8")),
        ("BOX", (0, 0), (-1, -1), .5, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return panel


def render_invoice(order, *, lookup_url):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=42, rightMargin=42,
                            topMargin=38, bottomMargin=38, title=f"Hóa đơn {order.code}", author="Thời Trang Bespoke")
    story = [
        paragraph("Thời Trang Bespoke", CAPTION),
        paragraph("Hóa đơn", HEADING),
        paragraph(f"{order.code} · Phiếu đơn hàng · {order.get_status_display()}", CAPTION),
        Spacer(1, 12),
        paragraph(f"Khách hàng: {order.customer_name} · {order.phone}"),
    ]
    if order.customer_address:
        story.append(paragraph(f"Địa chỉ: {order.customer_address}"))
    story.extend([
        paragraph(f"Ngày nhận: {order.received_date:%d/%m/%Y}   |   Hẹn giao: {order.due_date:%d/%m/%Y}"),
        Spacer(1, 12),
        invoice_lookup_panel(order, lookup_url, doc.width),
        Spacer(1, 14),
    ])

    rows = [[paragraph(label, TABLE_HEADING)
             for label in ("Sản phẩm", "SL", "Đơn giá", "Thành tiền")]]
    for item in order.products:
        description = [
            item.title, f"{item.product_type_label} · {item.material}",
            *(f"{label}: {value}" for label, value in (
                ("Màu", item.color), ("Khắc tên", item.engraving), ("Yêu cầu", item.specifications),
            ) if value),
        ]
        rows.append([
            paragraph("\n".join(description)), paragraph(item.quantity, MONEY),
            money(item.unit_price), money(item.line_total),
        ])

    table = LongTable(rows, colWidths=[doc.width - 246, 45, 100, 101], repeatRows=1, splitInRow=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), MAROON),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 1), (-1, -1), .5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([table, Spacer(1, 14)])

    total = order.final_amount if order.final_amount is not None else order.quote_amount
    totals = [
        ("Tổng tiền đã chốt" if order.final_amount is not None else "Báo giá", total),
        ("Đã nhận", order.total_paid),
    ]
    if total is not None:
        totals.append(("Còn phải thu" if order.final_amount is not None else "Còn lại theo báo giá",
                       max(total - order.total_paid, 0)))
    summary = Table([[paragraph(label), money(amount)] for label, amount in totals],
                    colWidths=[158, 120], hAlign="RIGHT")
    summary.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), .8, BORDER)]))
    story.append(summary)
    doc.build(story)
    buffer.seek(0)
    return buffer


@login_required
@require_safe
def invoice_pdf(request, pk):
    role = role_for(request.user)
    if not request.user.is_staff and role != Role.SALES:
        raise PermissionDenied
    orders = Order.objects.select_related("product_type").prefetch_related(
        Prefetch("extra_products", queryset=OrderLine.objects.select_related("product_type")), "payments",
    )
    order = get_object_or_404(scoped_orders(orders, request.user, role), pk=pk)
    lookup_url = request.build_absolute_uri(reverse("order-lookup"))
    response = FileResponse(render_invoice(order, lookup_url=lookup_url), filename=f"Hoa-don-{order.code}.pdf",
                            content_type="application/pdf")
    response["Cache-Control"] = "private, no-store"
    if request.method == "GET":
        record(AuditEntry.Action.PDF, "Đơn hàng", order.code)
    return response
