from pathlib import Path

import pytest

from app.uploads import build_turn_inputs, classify_upload, resolve_uploaded_file, sanitize_filename


def test_sanitize_filename_removes_parent_paths_and_control_chars() -> None:
    assert sanitize_filename("../../报告\nfinal.pdf") == "报告_final.pdf"
    assert sanitize_filename("...") == "upload"


@pytest.mark.parametrize(
    ("filename", "kind"),
    [("screen.PNG", "image"), ("voice.m4a", "audio"), ("design.svg", "document"), ("report.pdf", "document")],
)
def test_classify_upload(filename: str, kind: str) -> None:
    assert classify_upload(filename) == kind


def test_build_turn_inputs_uses_native_image_and_workspace_document(tmp_path: Path) -> None:
    image = tmp_path / ".codex-uploads" / "image" / "screen.png"
    document = tmp_path / ".codex-uploads" / "document" / "notes.txt"
    image.parent.mkdir(parents=True)
    document.parent.mkdir(parents=True)
    image.write_bytes(b"image")
    document.write_text("notes")

    inputs = build_turn_inputs("总结附件", [{"path": str(image)}, {"path": str(document)}], tmp_path)

    assert inputs[0]["type"] == "text"
    assert ".codex-uploads/document/notes.txt" in inputs[0]["text"]
    assert inputs[1] == {"type": "localImage", "path": str(image)}


def test_resolve_uploaded_file_rejects_files_outside_upload_root(tmp_path: Path) -> None:
    outside = tmp_path / "secret.txt"
    outside.write_text("secret")

    with pytest.raises(ValueError, match="受控上传目录"):
        resolve_uploaded_file(tmp_path, str(outside))
