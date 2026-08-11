import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from migration_intelligence.core.database import Base


class PersonaIntelligence(Base):
    __tablename__ = "persona_intelligence"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    migration_intelligence_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("migration_intelligence.id", ondelete="CASCADE"),
        nullable=False,
    )
    persona_profile: Mapped[str | None] = mapped_column(Text, nullable=True)
    adapted_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    prioritized_findings: Mapped[str | None] = mapped_column(Text, nullable=True)
    adapted_insights: Mapped[str | None] = mapped_column(Text, nullable=True)
    relevant_risks: Mapped[str | None] = mapped_column(Text, nullable=True)
    adapted_recommendations: Mapped[str | None] = mapped_column(Text, nullable=True)
    supporting_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    traceability_references: Mapped[str | None] = mapped_column(Text, nullable=True)
    persona_metadata: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
