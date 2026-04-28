import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.core.config import get_settings


def _allowed_suffix(name: str) -> bool:
    suffix = Path(name).suffix.lower()
    return suffix in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}


def save_uploaded_image(file: UploadFile) -> tuple[str, Path]:
    """
    将上传文件保存到 uploads/，返回 (相对路径字符串, 绝对路径)。
    """
    settings = get_settings()
    if not file.filename:
        raise HTTPException(status_code=400, detail="未提供文件名")

    if not _allowed_suffix(file.filename):
        raise HTTPException(
            status_code=400,
            detail="仅支持图片格式: .jpg .jpeg .png .gif .webp .bmp",
        )

    settings.uploads_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(file.filename).suffix.lower() or ".png"
    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest: Path = settings.uploads_dir.resolve() / safe_name

    max_bytes = settings.max_upload_mb * 1024 * 1024
    size = 0
    with dest.open("wb") as buffer:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                dest.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=413,
                    detail=f"文件超过上限 {settings.max_upload_mb} MB",
                )
            buffer.write(chunk)

    rel = str(Path("uploads") / safe_name).replace("\\", "/")
    return rel, dest
