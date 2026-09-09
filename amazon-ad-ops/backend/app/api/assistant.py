from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from ..connectors.assistant_chat import assistant_chat_store
from ..connectors.assistant_uploads import (
    UploadTooLargeError,
    attachment_metadata,
    cleanup_stale_uploads,
    delete_assistant_upload,
    resolve_assistant_upload,
    save_assistant_upload,
)
from ..domain.schemas import (
    AssistantAttachmentDeleteRead,
    AssistantAttachmentRead,
    AssistantChatCloseRead,
    AssistantMessageRequest,
)

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/messages")
async def stream_assistant_message(request: AssistantMessageRequest) -> StreamingResponse:
    try:
        session = await assistant_chat_store.get_or_create(request.chat_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return StreamingResponse(
        session.stream(request.message, request.attachments),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.post("/files", response_model=AssistantAttachmentRead)
async def upload_assistant_file(
    file: Annotated[UploadFile, File(description="AI 会话图片或文档附件")],
) -> AssistantAttachmentRead:
    cleanup_stale_uploads()
    try:
        return AssistantAttachmentRead.model_validate(await save_assistant_upload(file))
    except UploadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/files/{attachment_id}")
async def preview_assistant_file(attachment_id: str) -> FileResponse:
    try:
        path = resolve_assistant_upload(attachment_id)
        metadata = attachment_metadata(path, attachment_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(
        path,
        media_type=metadata["mime_type"],
        filename=metadata["name"],
        content_disposition_type="inline",
        headers={
            "Cache-Control": "private, max-age=300",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/files/{attachment_id}", response_model=AssistantAttachmentDeleteRead)
async def delete_assistant_file(attachment_id: str) -> AssistantAttachmentDeleteRead:
    return AssistantAttachmentDeleteRead(deleted=delete_assistant_upload(attachment_id))


@router.post("/{chat_id}/close", response_model=AssistantChatCloseRead)
async def close_assistant_chat(chat_id: str) -> AssistantChatCloseRead:
    return AssistantChatCloseRead(closed=await assistant_chat_store.close(chat_id))
