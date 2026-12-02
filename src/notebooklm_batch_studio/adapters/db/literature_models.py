"""ORM tables for the literature library: tracked items and their background jobs (SPEC-012, SPEC-030 R8)."""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from notebooklm_batch_studio.adapters.db.base import _DT, Base, utc_now
from notebooklm_batch_studio.domain.study_hierarchy import DEFAULT_LITERATURE_CATEGORY as _CAT

logger = logging.getLogger(__name__)


class LiteratureItemRecord(Base):
    """Database record for a tracked academic reference and its downloaded PDF (SPEC-012).

    Attributes:
        key: Unique literature key (filename stem, primary key).
        position: Display order index.
        input_text: Original user input (APA, DOI, or title).
        apa: Formatted APA 7 reference string.
        status: Current fetch status (`pending`, `downloaded`, `needs_review`, etc.).
        kind: Work kind (`article`, `book`, `chapter`, etc.).
        doi: Resolved DOI string.
        authors: JSON or semicolon-separated author list.
        year: Publication year.
        title: Work title.
        journal: Journal or container name.
        volume: Journal volume.
        issue: Journal issue.
        pages: Page range.
        publisher: Publisher name.
        file: Saved PDF filename relative to target directory.
        note: Download status or manual action note.
        source: URL where PDF was downloaded.
        check_note: Identification verification note.
        course_code: Optional linked course code (`courses.code`).
        target_category: Study category (default `01 Materials`).
        target_subfolder: Subfolder under category (default `Literature_Review`).
        imported_to_course: Whether the PDF has been imported into the course's NotebookLM sources.
        source_id: Remote Gemini Notebook source ID if uploaded.
        review_markdown: Generated Literature Review Markdown text.
        created_at: Creation timestamp (UTC).
        updated_at: Last update timestamp (UTC).
    """

    __tablename__ = "literature_items"

    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    input_text: Mapped[str] = mapped_column(Text, nullable=False)
    apa: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending", index=True)
    kind: Mapped[str] = mapped_column(String(30), nullable=False, default="article")
    doi: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    authors: Mapped[str] = mapped_column(Text, nullable=False, default="")
    year: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    journal: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    volume: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    issue: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    pages: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    publisher: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    file: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source: Mapped[str] = mapped_column(Text, nullable=False, default="")
    check_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    course_code: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("courses.code", ondelete="SET NULL"), nullable=True, index=True
    )
    target_category: Mapped[str] = mapped_column(
        String(60), nullable=False, default=_CAT, server_default=_CAT
    )
    target_subfolder: Mapped[str] = mapped_column(
        String(255), nullable=False, default="Literature_Review", server_default="Literature_Review"
    )
    imported_to_course: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    source_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    review_markdown: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(_DT, nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(_DT, nullable=False, default=utc_now, onupdate=utc_now)


class LiteratureJobRecord(Base):
    """Database record for a background literature fetch job (SPEC-012).

    Attributes:
        id: Auto-increment job ID.
        kind: Job kind (`download`, `identify`, `interactive`).
        state: Current state (`running`, `done`, `failed`).
        total: Total items in batch.
        done: Processed items count.
        message: Current status message.
        started_at: Start timestamp ISO string.
        finished_at: Completion timestamp ISO string or None.
    """

    __tablename__ = "literature_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    state: Mapped[str] = mapped_column(String(20), nullable=False, default="running")
    total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    done: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    started_at: Mapped[str] = mapped_column(String(64), nullable=False)
    finished_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
