from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import String, Text, DateTime, ForeignKey, Enum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class DocumentStatus(str, PyEnum):
    uploaded = "uploaded"
    parsing = "parsing"
    parsed = "parsed"
    classified = "classified"
    failed = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    filename: Mapped[str] = mapped_column(String(512))
    original_format: Mapped[str] = mapped_column(String(16))  # pdf | docx
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus), default=DocumentStatus.uploaded
    )
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    summary: Mapped[str | None] = mapped_column(Text(), nullable=True)

    clauses: Mapped[list["Clause"]] = relationship(back_populates="document", cascade="all, delete-orphan")
