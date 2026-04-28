from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class MemeIdentification(Base):
    """表情包鉴定记录（持久化上传与模型返回的属性）。"""

    __tablename__ = "meme_identifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    file_path: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    attack: Mapped[int] = mapped_column(Integer, nullable=False)
    defense: Mapped[int] = mapped_column(Integer, nullable=False)
    speed: Mapped[int] = mapped_column(Integer, nullable=False)
    hp: Mapped[int] = mapped_column(Integer, nullable=False)
    skill: Mapped[str] = mapped_column(String(128), nullable=False)
    rarity: Mapped[str] = mapped_column(String(64), nullable=False)
    emotion: Mapped[str] = mapped_column(String(64), nullable=False)

    raw_model_response: Mapped[str | None] = mapped_column(Text, nullable=True)
