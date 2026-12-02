"""Artifact types grouped by scope: per-lecture (chapter) types and whole-course types."""

from __future__ import annotations

import logging

from notebooklm_batch_studio.domain.models import (
    ArtifactType,
)

logger = logging.getLogger(__name__)


CHAPTER_TYPES = [t.value for t in ArtifactType if not t.value.startswith("course_")]


COURSE_TYPES = [t.value for t in ArtifactType if t.value.startswith("course_")]
