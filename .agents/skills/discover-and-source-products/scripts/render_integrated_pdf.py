#!/usr/bin/env python3
"""Render a self-contained product research PDF from the standard skill outputs."""

from __future__ import annotations

import argparse
import csv
import html
import re
from pathlib import Path

from openpyxl import load_workbook
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents


DARK = colors.HexColor("#16324F")
TEAL = colors.HexColor("#0F766E")
MID_TEAL = colors.HexColor("#3A8793")
AMBER = colors.HexColor("#F2B84B")
LIGHT_BLUE = colors.HexColor("#EAF2F8")
LIGHT_TEAL = colors.HexColor("#E8F5F2")
LIGHT_AMBER = colors.HexColor("#FFF4D6")
LIGHT_RED = colors.HexColor("#FCE8E6")
GRAY = colors.HexColor("#667085")
GRID = colors.HexColor("#D0D5DD")


def register_fonts() -> str:
    candidates = [
        Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
        Path("/System/Library/Fonts/STHeiti Light.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            pdfmetrics.registerFont(TTFont("ReportCN", str(candidate)))
            pdfmetrics.registerFontFamily(
                "ReportCN",
                normal="ReportCN",
                bold="ReportCN",
                italic="ReportCN",
                boldItalic="ReportCN",
            )
            return "ReportCN"
    return "Helvetica"


FONT = register_fonts()


def sanitize(text: object) -> str:
    value = "" if text is None else str(text)
    value = re.sub(r"[\u2010\u2011\u2012\u2013\u2014\u2015]", "-", value)
    return value.replace("\u00a0", " ").strip()


def inline_md(text: object) -> str:
    source = sanitize(text)
    tokens: list[str] = []

    def token(value: str) -> str:
        tokens.append(value)
        return f"@@TOKEN{len(tokens) - 1}@@"

    source = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: token(
            f'<link href="{html.escape(m.group(2), quote=True)}" color="#0F766E"><u>{html.escape(m.group(1))}</u></link>'
        ),
        source,
    )
    source = re.sub(
        r"\*\*([^*]+)\*\*",
        lambda m: token(f"<b>{html.escape(m.group(1))}</b>"),
        source,
    )
    source = re.sub(
        r"`([^`]+)`",
        lambda m: token(f'<font color="#475467">{html.escape(m.group(1))}</font>'),
        source,
    )
    escaped = html.escape(source)
    for index, value in enumerate(tokens):
        escaped = escaped.replace(f"@@TOKEN{index}@@", value)
    return escaped


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    styles = {
        "CoverTitle": ParagraphStyle(
            "CoverTitle", parent=base["Title"], fontName=FONT, fontSize=28, leading=38,
            textColor=colors.white, alignment=TA_LEFT, spaceAfter=18, wordWrap="CJK"
        ),
        "CoverSub": ParagraphStyle(
            "CoverSub", parent=base["BodyText"], fontName=FONT, fontSize=13, leading=22,
            textColor=colors.white, wordWrap="CJK"
        ),
        "CoverCell": ParagraphStyle(
            "CoverCell", parent=base["BodyText"], fontName=FONT, fontSize=7.5, leading=11,
            textColor=colors.white, wordWrap="CJK"
        ),
        "CoverHead": ParagraphStyle(
            "CoverHead", parent=base["BodyText"], fontName=FONT, fontSize=8, leading=12,
            textColor=DARK, wordWrap="CJK"
        ),
        "H1": ParagraphStyle(
            "H1", parent=base["Heading1"], fontName=FONT, fontSize=19, leading=26,
            textColor=DARK, spaceBefore=10, spaceAfter=10, keepWithNext=True, wordWrap="CJK"
        ),
        "H2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontName=FONT, fontSize=15, leading=21,
            textColor=TEAL, spaceBefore=8, spaceAfter=7, keepWithNext=True, wordWrap="CJK"
        ),
        "H3": ParagraphStyle(
            "H3", parent=base["Heading3"], fontName=FONT, fontSize=12, leading=18,
            textColor=MID_TEAL, spaceBefore=6, spaceAfter=5, keepWithNext=True, wordWrap="CJK"
        ),
        "Body": ParagraphStyle(
            "Body", parent=base["BodyText"], fontName=FONT, fontSize=9.2, leading=15,
            textColor=DARK, spaceAfter=6, wordWrap="CJK"
        ),
        "Small": ParagraphStyle(
            "Small", parent=base["BodyText"], fontName=FONT, fontSize=7.2, leading=11,
            textColor=DARK, wordWrap="CJK"
        ),
        "Tiny": ParagraphStyle(
            "Tiny", parent=base["BodyText"], fontName=FONT, fontSize=5.7, leading=8,
            textColor=DARK, wordWrap="CJK"
        ),
        "Caption": ParagraphStyle(
            "Caption", parent=base["BodyText"], fontName=FONT, fontSize=7.5, leading=11,
            textColor=GRAY, spaceBefore=3, spaceAfter=8, wordWrap="CJK"
        ),
        "Quote": ParagraphStyle(
            "Quote", parent=base["BodyText"], fontName=FONT, fontSize=9, leading=15,
            textColor=DARK, leftIndent=10, rightIndent=10, borderColor=TEAL,
            borderWidth=0, borderPadding=7, backColor=LIGHT_TEAL, spaceAfter=8, wordWrap="CJK"
        ),
        "Bullet": ParagraphStyle(
            "Bullet", parent=base["BodyText"], fontName=FONT, fontSize=9, leading=14,
            leftIndent=15, firstLineIndent=-8, bulletIndent=4, textColor=DARK,
            spaceAfter=3, wordWrap="CJK"
        ),
        "TOCHeading": ParagraphStyle(
            "TOCHeading", parent=base["Heading1"], fontName=FONT, fontSize=20, leading=28,
            textColor=DARK, spaceAfter=14, wordWrap="CJK"
        ),
    }
    return styles


STYLES = build_styles()


class ResearchDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str, report_title: str, **kwargs):
        super().__init__(filename, **kwargs)
        self.report_title = report_title
        self.heading_index = 0

    def beforeDocument(self):
        self.heading_index = 0

    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        if flowable.style.name not in {"H1", "H2", "H3"}:
            return
        level = {"H1": 0, "H2": 1, "H3": 2}[flowable.style.name]
        text = flowable.getPlainText()
        self.heading_index += 1
        key = f"heading-{self.heading_index}"
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(text, key, level=level, closed=False)
        self.notify("TOCEntry", (level, text, self.page, key))


def draw_cover(canvas, doc):
    width, height = A4
    canvas.saveState()
    canvas.setFillColor(DARK)
    canvas.rect(0, 0, width, height, stroke=0, fill=1)
    canvas.setFillColor(TEAL)
    canvas.rect(0, 0, 22 * mm, height, stroke=0, fill=1)
    canvas.setFillColor(AMBER)
    canvas.rect(22 * mm, 0, 3 * mm, height, stroke=0, fill=1)
    canvas.restoreState()


def draw_page(canvas, doc):
    width, height = doc.pagesize
    canvas.saveState()
    canvas.setStrokeColor(GRID)
    canvas.setLineWidth(0.4)
    canvas.line(doc.leftMargin, height - 14 * mm, width - doc.rightMargin, height - 14 * mm)
    canvas.setFont(FONT, 7)
    canvas.setFillColor(GRAY)
    canvas.drawString(doc.leftMargin, height - 10.5 * mm, sanitize(doc.report_title)[:55])
    canvas.drawRightString(width - doc.rightMargin, 9 * mm, f"第 {doc.page} 页")
    canvas.setFillColor(TEAL)
    canvas.rect(doc.leftMargin, 8.2 * mm, 22 * mm, 1.2 * mm, stroke=0, fill=1)
    canvas.restoreState()


def col_widths(count: int, available: float) -> list[float]:
    if count == 2:
        return [available * 0.24, available * 0.76]
    if count == 3:
        return [available * 0.22, available * 0.32, available * 0.46]
    if count == 4:
        return [available * 0.15, available * 0.25, available * 0.25, available * 0.35]
    if count == 5:
        return [available * 0.13, available * 0.20, available * 0.18, available * 0.22, available * 0.27]
    if count == 6:
        return [available * 0.08, available * 0.20, available * 0.13, available * 0.13, available * 0.13, available * 0.33]
    return [available / count] * count


def make_table(rows: list[list[object]], available: float, *, tiny: bool = False, widths=None) -> Table:
    style = STYLES["Tiny"] if tiny or len(rows[0]) >= 7 else STYLES["Small"]
    padding = 2 if tiny or len(rows[0]) >= 7 else 4
    data = [[Paragraph(inline_md(cell), style) for cell in row] for row in rows]
    table = Table(data, colWidths=widths or col_widths(len(rows[0]), available), repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, GRID),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7FAFC")]),
        ("LEFTPADDING", (0, 0), (-1, -1), padding),
        ("RIGHTPADDING", (0, 0), (-1, -1), padding),
        ("TOPPADDING", (0, 0), (-1, -1), padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
    ]))
    return table


def flush_paragraph(buffer: list[str], story: list):
    if not buffer:
        return
    story.append(Paragraph(inline_md(" ".join(buffer)), STYLES["Body"]))
    buffer.clear()


def markdown_story(markdown_path: Path, available: float) -> list:
    lines = markdown_path.read_text(encoding="utf-8").splitlines()
    story: list = []
    paragraph: list[str] = []
    index = 0
    while index < len(lines):
        raw = lines[index].rstrip()
        stripped = raw.strip()
        if not stripped:
            flush_paragraph(paragraph, story)
            index += 1
            continue
        if stripped == "---":
            flush_paragraph(paragraph, story)
            story.append(Spacer(1, 4))
            index += 1
            continue
        if stripped.startswith("# "):
            flush_paragraph(paragraph, story)
            index += 1
            continue
        if stripped.startswith("## "):
            flush_paragraph(paragraph, story)
            story.extend([CondPageBreak(55), Paragraph(inline_md(stripped[3:]), STYLES["H1"])])
            index += 1
            continue
        if stripped.startswith("### "):
            flush_paragraph(paragraph, story)
            story.extend([CondPageBreak(45), Paragraph(inline_md(stripped[4:]), STYLES["H2"])])
            index += 1
            continue
        if stripped.startswith("#### "):
            flush_paragraph(paragraph, story)
            story.append(Paragraph(inline_md(stripped[5:]), STYLES["H3"]))
            index += 1
            continue
        image_match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if image_match:
            flush_paragraph(paragraph, story)
            image_path = Path(image_match.group(2))
            if not image_path.is_absolute():
                image_path = markdown_path.parent / image_path
            if image_path.exists():
                img = Image(str(image_path))
                img._restrictSize(available, 145 * mm)
                img.hAlign = "CENTER"
                story.extend([Spacer(1, 4), img, Spacer(1, 4)])
            else:
                story.append(Paragraph(f"[图片未找到：{html.escape(str(image_path))}]", STYLES["Caption"]))
            index += 1
            continue
        if stripped.startswith("|"):
            flush_paragraph(paragraph, story)
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in table_lines]
            rows = [row for row in rows if not all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in row)]
            if rows:
                story.extend([make_table(rows, available), Spacer(1, 8)])
            continue
        if re.match(r"^[-*] ", stripped):
            flush_paragraph(paragraph, story)
            story.append(Paragraph(inline_md(stripped[2:]), STYLES["Bullet"], bulletText="•"))
            index += 1
            continue
        numbered = re.match(r"^(\d+)\.\s+(.*)", stripped)
        if numbered:
            flush_paragraph(paragraph, story)
            story.append(Paragraph(inline_md(numbered.group(2)), STYLES["Bullet"], bulletText=f"{numbered.group(1)}."))
            index += 1
            continue
        if stripped.startswith(">"):
            flush_paragraph(paragraph, story)
            story.append(Paragraph(inline_md(stripped.lstrip("> ")), STYLES["Quote"]))
            index += 1
            continue
        if stripped.startswith("*") and stripped.endswith("*"):
            flush_paragraph(paragraph, story)
            story.append(Paragraph(inline_md(stripped.strip("*")), STYLES["Caption"]))
            index += 1
            continue
        paragraph.append(stripped.rstrip("  "))
        index += 1
    flush_paragraph(paragraph, story)
    return story


def read_csv(path: Path | None) -> list[dict[str, str]]:
    if not path or not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def as_percent(value: object) -> str:
    try:
        return f"{float(value) * 100:.1f}%"
    except (TypeError, ValueError):
        return sanitize(value)


def as_money(value: object) -> str:
    try:
        return f"${float(value):,.2f}"
    except (TypeError, ValueError):
        return sanitize(value)


def product_appendix(rows: list[dict[str, str]], available: float) -> list:
    story: list = [Paragraph("附录 C：产品机会完整评分记录", STYLES["H1"])]
    score_fields = [
        ("需求", "demand"), ("趋势", "trend"), ("问题价值", "problem_value"),
        ("差异化", "differentiation"), ("经济性", "economics"),
        ("渠道适配", "channel_fit"), ("供应", "sourcing"),
        ("运营", "operations"), ("证据置信度", "evidence_confidence"),
    ]
    for row in rows:
        score_text = "；".join(f"{label} {row.get(key, '')}" for label, key in score_fields)
        details = [
            ["字段", "内容"],
            ["产品/细分", f"{row.get('product', '')}｜{row.get('segment', '')}"],
            ["Gate/阶段", f"{row.get('gate', '')}｜{row.get('stage', '')}"],
            ["九维评分", score_text],
            ["基础/风险/最终", f"{row.get('base_score', '')} / {row.get('risk_penalty', '')} / {row.get('final_score', '')}"],
            ["渠道结论", f"首选 {row.get('best_channel', '未取得')}；第二渠道 {row.get('second_channel', '未取得')}；Amazon {as_percent(row.get('amazon_base_margin'))}；TikTok {as_percent(row.get('tiktok_base_margin'))}；独立站 {as_percent(row.get('dtc_base_margin'))}"],
            ["首选渠道基准经济性", f"售价 {as_money(row.get('base_retail_usd'))}；EXW {as_money(row.get('base_exw_usd'))} / ¥{row.get('base_exw_cny', '')}；净利润 {as_money(row.get('best_base_net_profit_usd') or row.get('base_net_profit_usd'))}；净利率 {as_percent(row.get('best_base_net_margin') or row.get('base_net_margin'))}"],
            ["推荐理由", row.get("recommendation_reason", "")],
            ["最大反对理由", row.get("main_objection", "")],
            ["可推翻结论的证据", row.get("kill_evidence", "")],
            ["参考图与改良图解", row.get("reference_image_notes", "") or row.get("visual_evidence", "未取得")],
            ["参考图原始页面", "；".join(f"[图片来源{i + 1}]({url.strip()})" for i, url in enumerate(row.get("reference_image_urls", "").split("|")) if url.strip()) or "未取得"],
            ["来源", "；".join(f"[来源{i + 1}]({url.strip()})" for i, url in enumerate(row.get("source_urls", "").split("|")) if url.strip())],
        ]
        story.extend([
            Paragraph(f"{row.get('rank', '')}. {inline_md(row.get('product', ''))}", STYLES["H2"]),
            make_table(details, available), Spacer(1, 10)
        ])
    return story


def supplier_appendix(rows: list[dict[str, str]], available: float) -> list:
    story: list = [Paragraph("附录 D：国内供应商完整评分记录", STYLES["H1"])]
    score_fields = [
        ("制造身份", "identity_manufacturing"), ("规模产能", "scale_capacity"),
        ("类目专注", "category_specialization"), ("质量合规", "quality_compliance"),
        ("研发定制", "rnd_customization"), ("客户出口", "customer_export_evidence"),
        ("行业地位", "industry_standing"), ("商务", "commercial_terms"),
        ("交付韧性", "delivery_resilience"), ("合作质量", "cooperation_quality"),
        ("证据置信度", "evidence_confidence"),
    ]
    for row in rows:
        score_text = "；".join(f"{label} {row.get(key, '')}" for label, key in score_fields)
        supplier_name = row.get("supplier") or row.get("supplier_name", "")
        matched_product = row.get("matched_product") or row.get("matched_products") or row.get("product_scope", "")
        location = row.get("location") or row.get("province_city", "")
        role = row.get("role") or row.get("supplier_role", "")
        gate = row.get("gate") or row.get("gate_status", "")
        grade = row.get("mechanical_grade") or row.get("preliminary_tier", "")
        source = row.get("source_url") or row.get("profile_url", "")
        source_link = f"[打开公开来源]({source})" if source else "未取得"
        store_name = row.get("store_name", "") or "店铺"
        store_link = f"[{store_name}]({row.get('profile_url')})" if row.get("profile_url") else "未取得"
        product_link = f"[打开对应商品]({row.get('product_url')})" if row.get("product_url") else "未取得"
        contact_parts = [
            value for value in (
                " ".join(value for value in (row.get("contact_person", ""), row.get("contact_role", "")) if value).strip(),
                row.get("chat_contact", ""), row.get("public_phone", ""), row.get("public_email", "")
            ) if value
        ]
        contact_text = "；".join(contact_parts) or "未取得/需登录"
        details = [
            ["字段", "内容"],
            ["供应商/产品", f"{supplier_name}｜{matched_product}"],
            ["法律主体", row.get("legal_entity", "") or "未取得"],
            ["地区/角色", f"{location}｜{role}"],
            ["1688/平台店铺", store_link],
            ["对应商品", product_link],
            ["公开商务联系", contact_text],
            ["联系/报价状态", f"{row.get('contact_status', '未联系')}；最后联系 {row.get('last_contacted_at', '未取得')}；核验 {row.get('verified_at', '未取得')}"],
            ["Gate/机械等级", f"{gate}｜{grade}"],
            ["十一维评分", score_text],
            ["基础/风险/最终", f"{row.get('base_score', '')} / {row.get('risk_penalty', '')} / {row.get('final_score', '')}"],
            ["审计优先级", row.get("audit_priority", "")],
            ["推荐/保留理由", row.get("reason", "") or row.get("evidence_notes", "")],
            ["公开来源", source_link],
        ]
        story.extend([
            Paragraph(f"{row.get('rank', '')}. {inline_md(supplier_name)}", STYLES["H2"]),
            make_table(details, available), Spacer(1, 10)
        ])
    return story


def longlist_appendix(rows: list[dict[str, str]], available: float) -> list:
    if not rows:
        return []
    keys = list(rows[0].keys())
    header_map = {
        "id": "序号", "index": "序号", "rank": "序号", "product": "产品", "track": "赛道",
        "category": "赛道", "research_stage": "研究阶段", "stage": "研究阶段",
        "decision": "结论", "reason": "筛选理由", "screening_reason": "筛选理由"
    }
    table_rows = [[header_map.get(key, key) for key in keys]]
    table_rows += [[row.get(key, "") for key in keys] for row in rows]
    return [Paragraph("附录 A：25 项产品长名单与淘汰日志", STYLES["H1"]), make_table(table_rows, available, tiny=True), Spacer(1, 10)]


def evidence_appendix(rows: list[dict[str, str]], available: float) -> list:
    if not rows:
        return []
    header = ["ID", "主题", "关键结论", "发布方/平台", "观察日期", "证据类型", "局限", "来源"]
    table_rows = [header]
    for row in rows:
        url = row.get("url") or row.get("URL") or ""
        table_rows.append([
            row.get("evidence_id") or row.get("证据ID") or row.get("id") or "",
            row.get("topic") or row.get("主题") or "",
            row.get("conclusion") or row.get("claim") or row.get("关键结论") or "",
            row.get("publisher_platform") or row.get("发布方/平台") or "",
            row.get("observed_at") or row.get("observed_date") or row.get("观察日期") or "",
            row.get("evidence_type") or row.get("证据类型") or "",
            row.get("limitation") or row.get("局限") or "",
            f"[打开来源]({url})" if url else "未取得",
        ])
    widths = [available * x for x in [0.05, 0.10, 0.27, 0.09, 0.08, 0.11, 0.22, 0.08]]
    return [Paragraph("附录 E：完整证据台账", STYLES["H1"]), make_table(table_rows, available, tiny=True, widths=widths), Spacer(1, 10)]


def workbook_appendices(workbook_path: Path | None, available: float) -> list:
    if not workbook_path or not workbook_path.exists():
        return []
    wb = load_workbook(workbook_path, data_only=True, read_only=True)
    story: list = [Paragraph("附录 B：完整渠道 × 三情景经济性", STYLES["H1"])]
    if "渠道结论" in wb.sheetnames:
        ws = wb["渠道结论"]
        rows = [[ws.cell(r, c).value for c in range(1, 11)] for r in range(2, 9)]
        for r in range(1, len(rows)):
            for c in range(1, 7):
                rows[r][c] = as_percent(rows[r][c])
        story.extend([Paragraph("B1. 渠道选择摘要", STYLES["H2"]), make_table(rows, available, tiny=True), Spacer(1, 10)])
    if "渠道情景经济性" in wb.sheetnames:
        ws = wb["渠道情景经济性"]
        values = list(ws.iter_rows(min_row=2, max_row=56, min_col=1, max_col=22, values_only=True))
        headers = list(values[0])
        data = values[1:]
        cost_idx = [0, 2, 3, 4, 5, 6, 7, 10, 17, 18, 19, 20]
        fee_idx = [0, 2, 8, 9, 11, 12, 13, 14, 15, 16]
        for channel_index, channel in enumerate(["Amazon", "TikTok Shop", "独立站"], start=2):
            channel_data = [record for record in data if sanitize(record[1]) == channel]
            for suffix, title, indices in [
                ("a", "成本、利润与边界", cost_idx),
                ("b", "费率与费用", fee_idx),
            ]:
                rows = [[headers[i] for i in indices]]
                for record in channel_data:
                    formatted = []
                    for i in indices:
                        value = record[i]
                        if i in {8, 11, 13, 15, 18, 19}:
                            formatted.append(as_percent(value))
                        elif i not in {0, 2}:
                            formatted.append(as_money(value))
                        else:
                            formatted.append(sanitize(value))
                    rows.append(formatted)
                story.extend([
                    Paragraph(f"B{channel_index}{suffix}. {channel} - {title}", STYLES["H2"]),
                    make_table(rows, available, tiny=True), Spacer(1, 10)
                ])
    story.append(Paragraph("附录 F：模型假设、评分权重与校验", STYLES["H1"]))
    if "假设与权重" in wb.sheetnames:
        ws = wb["假设与权重"]
        assumptions = [[ws.cell(r, 1).value, ws.cell(r, 2).value] for r in range(4, 11)]
        channel_assumptions = [[ws.cell(r, c).value for c in range(4, 12)] for r in range(4, 8)]
        for r in range(1, len(channel_assumptions)):
            for c in [1, 2, 3, 4, 6, 7]:
                channel_assumptions[r][c] = as_percent(channel_assumptions[r][c])
            channel_assumptions[r][5] = f"{float(channel_assumptions[r][5]):.2f}x"
        product_weights = [[ws.cell(13, 1).value, ws.cell(13, 2).value]] + [[ws.cell(r, 1).value, as_percent(ws.cell(r, 2).value)] for r in range(14, 23)]
        supplier_weights = [[ws.cell(13, 4).value, ws.cell(13, 5).value]] + [[ws.cell(r, 4).value, as_percent(ws.cell(r, 5).value)] for r in range(14, 25)]
        story.extend([
            Paragraph("F1. 模型假设", STYLES["H2"]), make_table([["假设", "值"]] + assumptions, available), Spacer(1, 8),
            Paragraph("F2. 三渠道情景输入", STYLES["H2"]), make_table(channel_assumptions, available, tiny=True), Spacer(1, 8),
            Paragraph("F3. 产品评分权重", STYLES["H2"]), make_table(product_weights, available), Spacer(1, 8),
            Paragraph("F4. 供应商评分权重", STYLES["H2"]), make_table(supplier_weights, available), Spacer(1, 8),
        ])
    if "校验" in wb.sheetnames:
        ws = wb["校验"]
        rows = [[ws.cell(r, c).value for c in range(1, 8)] for r in range(3, 11)]
        story.extend([Paragraph("F5. 模型校验", STYLES["H2"]), make_table(rows, available, tiny=True)])
    return story


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--title", default="海外多平台选品与国内供应链研究报告")
    parser.add_argument("--subtitle", default="需求、竞争、利润、创新、风险、供应链与执行路线的一体化决策文件")
    parser.add_argument("--version", default="v1.0")
    parser.add_argument("--date", default="")
    parser.add_argument("--opportunities", type=Path)
    parser.add_argument("--suppliers", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--longlist", type=Path)
    parser.add_argument("--workbook", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    portrait_width, portrait_height = A4
    landscape_width, landscape_height = landscape(A4)
    left = right = 17 * mm
    top = 20 * mm
    bottom = 15 * mm
    doc = ResearchDocTemplate(
        str(args.output), args.title, pagesize=A4,
        leftMargin=left, rightMargin=right, topMargin=top, bottomMargin=bottom,
        title=args.title, author="discover-and-source-products", subject=args.subtitle,
    )
    cover_frame = Frame(left, bottom, portrait_width - left - right, portrait_height - top - bottom, id="cover")
    body_frame = Frame(left, bottom, portrait_width - left - right, portrait_height - top - bottom, id="body")
    landscape_frame = Frame(left, bottom, landscape_width - left - right, landscape_height - top - bottom, id="landscape")
    doc.addPageTemplates([
        PageTemplate(id="Cover", pagesize=A4, frames=[cover_frame], onPage=draw_cover),
        PageTemplate(id="Body", pagesize=A4, frames=[body_frame], onPage=draw_page),
        PageTemplate(id="Landscape", pagesize=landscape(A4), frames=[landscape_frame], onPage=draw_page),
    ])

    story: list = [Spacer(1, 48 * mm)]
    story.append(Paragraph(inline_md(args.title), STYLES["CoverTitle"]))
    story.append(Paragraph(inline_md(args.subtitle), STYLES["CoverSub"]))
    story.append(Spacer(1, 18 * mm))
    meta = [
        ["报告版本", args.version], ["研究日期", args.date or "未指定"],
        ["主报告原则", "所有决策相关内容均在本 PDF 内；附件不是理解结论的前提"],
        ["阶段结论", "VALIDATE / SAMPLE / WATCH / HOLD / NO-GO 不是大货批准"],
    ]
    cover_data = [[Paragraph("项目", STYLES["CoverHead"]), Paragraph("内容", STYLES["CoverHead"])]]
    cover_data += [[Paragraph(inline_md(key), STYLES["CoverCell"]), Paragraph(inline_md(value), STYLES["CoverCell"])] for key, value in meta]
    cover_table = Table(cover_data, colWidths=col_widths(2, portrait_width - left - right), hAlign="LEFT")
    cover_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AMBER),
        ("TEXTCOLOR", (0, 0), (-1, 0), DARK),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#244560")),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#5A7186")),
    ]))
    story.append(cover_table)
    story.extend([NextPageTemplate("Body"), PageBreak(), Paragraph("目录", STYLES["TOCHeading"])])
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle("TOC1", fontName=FONT, fontSize=10, leading=16, leftIndent=0, textColor=DARK),
        ParagraphStyle("TOC2", fontName=FONT, fontSize=8.5, leading=13, leftIndent=12, textColor=TEAL),
        ParagraphStyle("TOC3", fontName=FONT, fontSize=7.5, leading=11, leftIndent=24, textColor=GRAY),
    ]
    story.extend([toc, PageBreak()])
    portrait_available = portrait_width - left - right
    landscape_available = landscape_width - left - right
    story.extend(markdown_story(args.markdown, portrait_available))
    story.extend([NextPageTemplate("Landscape"), PageBreak()])
    story.extend(longlist_appendix(read_csv(args.longlist), landscape_available))
    story.extend(workbook_appendices(args.workbook, landscape_available))
    story.extend(product_appendix(read_csv(args.opportunities), landscape_available))
    story.extend(supplier_appendix(read_csv(args.suppliers), landscape_available))
    story.extend(evidence_appendix(read_csv(args.evidence), landscape_available))
    doc.multiBuild(story)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
