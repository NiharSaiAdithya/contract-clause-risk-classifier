from sqlalchemy import Float, Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class ShapExplanation(Base):
    """Per-token SHAP attribution for a classification, driving the highlighted-words explanation."""

    __tablename__ = "shap_explanations"

    id: Mapped[int] = mapped_column(primary_key=True)
    classification_id: Mapped[int] = mapped_column(ForeignKey("classifications.id"))
    token: Mapped[str] = mapped_column(String(128))
    token_index: Mapped[int] = mapped_column(Integer)
    shap_value: Mapped[float] = mapped_column(Float)

    classification: Mapped["Classification"] = relationship(back_populates="shap_tokens")
