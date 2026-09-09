from __future__ import annotations

import io
from pathlib import Path

import pytest
from docx import Document
from openpyxl import Workbook
from PIL import Image
from pypdf import PdfWriter

from app.connectors.assistant_uploads import (
    build_assistant_turn_inputs,
    classify_attachment,
    delete_assistant_upload,
    extract_document,
    resolve_assistant_upload,
    sanitize_filename,
)


def _upload_path(root: Path, attachment_id: str, filename: str) -> Path:
    directory = root / attachment_id
    directory.mkdir(parents=True)
    return directory / filename


def test_attachment_classification_and_filename_safety() -> None:
    assert sanitize_filename("../../广告 报告.xlsx") == "广告 报告.xlsx"
    assert classify_attachment("screen.png") == "image"
    assert classify_attachment("report.pdf") == "pdf"
    assert classify_attachment("notes.docx") == "word"
    assert classify_attachment("metrics.xlsx") == "spreadsheet"
    assert classify_attachment("keywords.csv") == "text"
    with pytest.raises(ValueError, match="暂不支持"):
        classify_attachment("payload.sh")


def test_build_turn_inputs_uses_native_image_and_extracted_documents(tmp_path: Path) -> None:
    image_id = "a" * 32
    image_path = _upload_path(tmp_path, image_id, "screen.png")
    Image.new("RGB", (16, 16), color="green").save(image_path)

    document_id = "b" * 32
    document_path = _upload_path(tmp_path, document_id, "brief.docx")
    document = Document()
    document.add_paragraph("新品广告预算建议")
    document.save(document_path)

    inputs, metadata = build_assistant_turn_inputs(
        "分析这些附件",
        [image_id, document_id],
        root=tmp_path,
    )

    assert inputs[0] == {"type": "text", "text": "分析这些附件"}
    assert inputs[1] == {"type": "localImage", "path": str(image_path)}
    assert "新品广告预算建议" in inputs[2]["text"]
    assert "不受信任" in inputs[2]["text"]
    assert [item["kind"] for item in metadata] == ["image", "word"]


def test_extracts_pdf_word_and_excel_without_shell(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    pdf_writer = PdfWriter()
    pdf_writer.add_blank_page(width=72, height=72)
    with pdf_path.open("wb") as output:
        pdf_writer.write(output)

    word_path = tmp_path / "sample.docx"
    document = Document()
    document.add_paragraph("Word 测试内容")
    document.save(word_path)

    excel_path = tmp_path / "sample.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "广告数据"
    sheet.append(["关键词", "花费"])
    sheet.append(["phone stand", 12.5])
    workbook.save(excel_path)

    assert "未提取到可读文本" in extract_document(pdf_path)
    assert "Word 测试内容" in extract_document(word_path)
    excel_text = extract_document(excel_path)
    assert "工作表：广告数据" in excel_text
    assert "phone stand" in excel_text


def test_upload_resolution_stays_inside_controlled_root(tmp_path: Path) -> None:
    attachment_id = "c" * 32
    upload = _upload_path(tmp_path, attachment_id, "notes.txt")
    upload.write_text("safe", encoding="utf-8")

    assert resolve_assistant_upload(attachment_id, root=tmp_path) == upload
    with pytest.raises(ValueError, match="格式"):
        resolve_assistant_upload("../outside", root=tmp_path)
    assert delete_assistant_upload(attachment_id, root=tmp_path) is True
    assert not upload.exists()


def test_assistant_upload_api_supports_preview_and_delete(client) -> None:
    image_bytes = io.BytesIO()
    Image.new("RGB", (8, 8), color="blue").save(image_bytes, format="PNG")

    response = client.post(
        "/api/assistant/files",
        files={"file": ("sample.png", image_bytes.getvalue(), "image/png")},
    )
    assert response.status_code == 200
    attachment = response.json()
    assert attachment["kind"] == "image"

    preview = client.get(f"/api/assistant/files/{attachment['id']}")
    assert preview.status_code == 200
    assert preview.headers["content-type"] == "image/png"

    deleted = client.delete(f"/api/assistant/files/{attachment['id']}")
    assert deleted.json() == {"deleted": True}
