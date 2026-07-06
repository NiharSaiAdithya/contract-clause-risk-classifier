from sqlalchemy import String, Text, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class ClauseType(Base):
    """Lookup table for the fixed clause-type shortlist (Termination, Auto-Renewal, etc.)."""

    __tablename__ = "clause_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)


class Clause(Base):
    __tablename__ = "clauses"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"))
    order_index: Mapped[int] = mapped_column(Integer)  # position of clause within the document
    text: Mapped[str] = mapped_column(Text)
    start_offset: Mapped[int] = mapped_column(Integer)
    end_offset: Mapped[int] = mapped_column(Integer)

    document: Mapped["Document"] = relationship(back_populates="clauses")
    classification: Mapped["Classification"] = relationship(
        back_populates="clause", uselist=False, cascade="all, delete-orphan"
    )
    risk_label: Mapped["RiskLabel"] = relationship(
        back_populates="clause", uselist=False, cascade="all, delete-orphan"
    )
