import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from migration_intelligence.core.database import Base

if TYPE_CHECKING:
    from migration_intelligence.models.project import Project


class Context(Base):
    __tablename__ = "context"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project.id", ondelete="CASCADE"),
        nullable=False,
    )
    project_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    technology_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    version_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    dependency_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    configuration_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    infrastructure_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    architecture_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    traceability_view: Mapped[str | None] = mapped_column(Text, nullable=True)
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

    project: Mapped["Project"] = relationship(back_populates="contexts")
    versions: Mapped[list["ContextVersion"]] = relationship(
        back_populates="context",
        cascade="all, delete-orphan",
        order_by="ContextVersion.version_number",
    )


class ContextVersion(Base):
    __tablename__ = "context_version"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    context_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("context.id", ondelete="CASCADE"),
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    project_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    technology_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    version_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    dependency_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    configuration_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    infrastructure_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    architecture_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    traceability_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    context: Mapped["Context"] = relationship(back_populates="versions")
