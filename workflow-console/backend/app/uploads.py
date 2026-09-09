from __future__ import annotations

import contextlib
import mimetypes
import re
import uuid
from pathlib import Path
from typing import Any

from fastapi import UploadFile


MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_ATTACHMENTS_PER_TURN = 8
UPLOAD_DIR_NAME = ".codex-uploads"
_CHUNK_SIZE = 1024 * 1024
_IMAGE_SUFFIXES = {".gif", ".jpeg", ".jpg", ".png", ".webp"}
_AUDIO_SUFFIXES = {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".wav", ".webm"}


def sanitize_filename(filename: str | None) -> str:
    """保留可读文件名，同时阻止路径穿越和控制字符。"""
    basename = Path(filename or "upload").name
    safe = re.sub(r"[^\w.() \-]+", "_", basename, flags=re.UNICODE).strip(" .")
    if not safe:
        safe = "upload"
    if len(safe) <= 180:
        return safe
    suffix = Path(safe).suffix[:20]
    return f"{safe[: 180 - len(suffix)]}{suffix}"


def classify_upload(filename: str, content_type: str | None = None) -> str:
    suffix = Path(filename).suffix.lower()
    mime = (content_type or "").lower()
    if suffix in _IMAGE_SUFFIXES or (mime.startswith("image/") and suffix != ".svg"):
        return "image"
    if suffix in _AUDIO_SUFFIXES or mime.startswith("audio/"):
        return "audio"
    return "document"


async def save_upload(upload: UploadFile, workdir: Path) -> dict[str, Any]:
    filename = sanitize_filename(upload.filename)
    upload_dir = (workdir / UPLOAD_DIR_NAME / uuid.uuid4().hex).resolve()
    upload_root = (workdir / UPLOAD_DIR_NAME).resolve()
    if not upload_dir.is_relative_to(upload_root):
        raise ValueError("上传目录不在当前工作区内")

    upload_dir.mkdir(parents=True, exist_ok=False)
    target = upload_dir / filename
    size = 0
    try:
        with target.open("xb") as output:
            while chunk := await upload.read(_CHUNK_SIZE):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise ValueError(f"文件不能超过 {MAX_UPLOAD_BYTES // 1024 // 1024} MB")
                output.write(chunk)
        if size == 0:
            raise ValueError("不能上传空文件")
    except Exception:
        with contextlib.suppress(FileNotFoundError):
            target.unlink()
        with contextlib.suppress(OSError):
            upload_dir.rmdir()
        raise
    finally:
        await upload.close()

    content_type = upload.content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
    return {
        "id": upload_dir.name,
        "name": filename,
        "path": str(target),
        "relativePath": str(target.relative_to(workdir)),
        "size": size,
        "mimeType": content_type,
        "kind": classify_upload(filename, content_type),
    }


def resolve_uploaded_file(workdir: Path, requested_path: str) -> Path:
    if not requested_path:
        raise ValueError("附件路径不能为空")
    candidate = Path(requested_path).expanduser()
    if not candidate.is_absolute():
        candidate = workdir / candidate
    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError as exc:
        raise ValueError("附件不存在或已经被移除") from exc

    upload_root = (workdir / UPLOAD_DIR_NAME).resolve()
    if not resolved.is_file() or not resolved.is_relative_to(upload_root):
        raise ValueError("附件必须来自当前工作区的受控上传目录")
    return resolved


def build_turn_inputs(text: str, attachments: list[dict[str, Any]], workdir: Path) -> list[dict[str, Any]]:
    if len(attachments) > MAX_ATTACHMENTS_PER_TURN:
        raise ValueError(f"每次最多发送 {MAX_ATTACHMENTS_PER_TURN} 个附件")

    resolved: list[tuple[Path, str]] = []
    for attachment in attachments:
        if not isinstance(attachment, dict):
            raise ValueError("附件格式不正确")
        path = resolve_uploaded_file(workdir, str(attachment.get("path", "")))
        # 根据实际保存的文件名推断媒体处理方式，不信任浏览器传入的类型。
        resolved.append((path, classify_upload(path.name)))

    if not text and not resolved:
        raise ValueError("消息或附件不能为空")

    prompt = text or "请理解并分析我上传的文件，概括关键内容并指出值得注意的问题。"
    if resolved:
        file_lines = "\n".join(f"- `{path.relative_to(workdir)}`（{kind}）" for path, kind in resolved)
        prompt += (
            "\n\n我上传了以下文件，它们都位于当前工作区内：\n"
            f"{file_lines}\n"
            "请按任务需要使用工作区文件或终端工具读取 document 文件；图片和音频还会作为原生媒体输入附在本消息中。"
        )

    inputs: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
    for path, kind in resolved:
        if kind == "image":
            inputs.append({"type": "localImage", "path": str(path)})
        elif kind == "audio":
            inputs.append({"type": "localAudio", "path": str(path)})
    return inputs
