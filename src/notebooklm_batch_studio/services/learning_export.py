"""Export learning data (quizzes, mistakes, reviews, finished steps) as CSV files in a zip (SPEC-031 R24).

UTF-8 with BOM so Excel and Numbers open Chinese text correctly.
"""

from __future__ import annotations

import csv
import io
import logging
import zipfile
from typing import Any

logger = logging.getLogger(__name__)


def build_export_zip(tables: dict[str, list[dict[str, Any]]]) -> bytes:
    """Build a zip with one `<table>.csv` per table.

    Args:
        tables: Table name -> rows (dicts with the same keys).

    Returns:
        Zip file bytes.
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, rows in tables.items():
            text = io.StringIO()
            fields = list(rows[0].keys()) if rows else []
            writer = csv.DictWriter(text, fieldnames=fields)
            if fields:
                writer.writeheader()
                writer.writerows(rows)
            zf.writestr(f"{name}.csv", "﻿" + text.getvalue())
    logger.info("Learning export built tables=%s", {k: len(v) for k, v in tables.items()})
    return buf.getvalue()
