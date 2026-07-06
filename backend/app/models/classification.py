from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Float, String, Boolean, Text, DateTime, ForeignKey, Enum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class RiskLevel(str, PyEnum):
    low = "low"
    medium = "medium"
    high = "high"


class Classification(Base):
    """Model-predicted clause type for a clause (the classifier's output)."""

    __tablename__ = "classifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    clause_id: Mapped[int] = mapped_column(ForeignKey("clauses.id"), unique=True)
    clause_type_id: Mapped[int] = mapped_column(ForeignKey("clause_types.id"))
    confidence: Mapped[float] = mapped_column(Float)
    model_version: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    clause: Mapped["Clause"] = relationship(back_populates="classification")
    clause_type: Mapped["ClauseType"] = relationship()
    shap_tokens: Mapped[list["ShapExplanation"]] = relationship(
        back_populates="classification",
        order_by="ShapExplanation.token_index",
        cascade="all, delete-orphan",
    )


class RiskLabel(Base):
    """Risk score for a clause: rule-derived first pass, optionally hand-verified."""

    __tablename__ = "risk_labels"

    id: Mapped[int] = mapped_column(primary_key=True)
    clause_id: Mapped[int] = mapped_column(ForeignKey("clauses.id"), unique=True)
    risk_level: Mapped[RiskLevel] = mapped_column(Enum(RiskLevel))
    rule_derived: Mapped[bool] = mapped_column(Boolean, default=True)
    human_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    clause: Mapped["Clause"] = relationship(back_populates="risk_label")
