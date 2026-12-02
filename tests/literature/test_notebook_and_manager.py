"""SPEC-033 R6 / S5: literature notebook service and manager batch processing, offline.

The Gemini Notebook client, the repository and the download sources are small in-memory fakes, so the
sync, review, quota-wait and batch paths run without network or browser.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
import unittest
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import ConflictError, NotFoundError, QuotaExceededError
from notebooklm_batch_studio.domain.literature.literature import Reference
from notebooklm_batch_studio.domain.literature.tracker import ItemStatus, TrackedItem
from notebooklm_batch_studio.services.literature.download_ports import Sources
from notebooklm_batch_studio.services.literature.manager import LiteratureManager, ProcessBatchOptions
from notebooklm_batch_studio.services.literature.notebook_service import (
    PREF_KEY_NOTEBOOK_ID,
    LiteratureNotebookService,
)

logger = logging.getLogger(__name__)


class FakeRepo:
    """Literature repository kept in a dict."""

    def __init__(self, items: list[TrackedItem]) -> None:
        """Store items.

        Args:
            items: Initial items.
        """
        self.items = {i.key: i for i in items}

    def list_items(self, course_code: str | None = None) -> list[TrackedItem]:
        """All items.

        Args:
            course_code: Ignored filter.

        Returns:
            Items in insertion order.
        """
        return list(self.items.values())

    def get_item(self, key: str) -> TrackedItem | None:
        """One item.

        Args:
            key: Item key.

        Returns:
            Item or None.
        """
        return self.items.get(key)

    def upsert_item(self, item: TrackedItem, position: int | None = None) -> None:
        """Save an item.

        Args:
            item: Item.
            position: Ignored.
        """
        self.items[item.key] = item


class FakePrefs:
    """Preferences in a dict."""

    def __init__(self) -> None:
        """Start empty."""
        self.values: dict[str, Any] = {}

    def get_all(self) -> dict[str, Any]:
        """Return all values.

        Returns:
            Copy of the stored values.
        """
        return dict(self.values)

    def update(self, patch: dict[str, Any]) -> None:
        """Merge values.

        Args:
            patch: New values.
        """
        self.values.update(patch)


class FakeNotebook:
    """Gemini Notebook client that records calls; `fail_first` raises a quota error once."""

    def __init__(self, fail_first: Exception | None = None) -> None:
        """Set up.

        Args:
            fail_first: Exception for the first `ask`, then succeed.
        """
        self.uploaded: list[str] = []
        self.asked: list[str] = []
        self.fail_first = fail_first
        self.created = 0

    async def find_notebook_by_title(self, title: str) -> str | None:
        """No existing notebook.

        Args:
            title: Notebook title.

        Returns:
            None.
        """
        return None

    async def create_notebook(self, title: str) -> str:
        """Create one.

        Args:
            title: Notebook title.

        Returns:
            New id.
        """
        self.created += 1
        return "nb-1"

    async def list_ready_sources(self, nb_id: str) -> dict[str, str]:
        """One source already uploaded under its file name.

        Args:
            nb_id: Notebook id.

        Returns:
            File name -> source id.
        """
        return {"already.pdf": "src-already"}

    async def upload_source(self, nb_id: str, path: str) -> str:
        """Record an upload.

        Args:
            nb_id: Notebook id.
            path: PDF path.

        Returns:
            Source id.
        """
        self.uploaded.append(Path(path).name)
        return f"src-{Path(path).stem}"

    async def wait_source_ready(self, nb_id: str, src_id: str) -> None:
        """Ready at once.

        Args:
            nb_id: Notebook id.
            src_id: Source id.
        """

    async def ask_qa(self, nb_id: str, question: str) -> dict[str, Any]:
        """Answer a question.

        Args:
            nb_id: Notebook id.
            question: Question.

        Returns:
            Answer and references.
        """
        return {"answer": f"A: {question}", "references": []}

    async def ask(self, nb_id: str, prompt: str, source_ids: list[str] | None = None) -> str:
        """Write a review (or fail once).

        Args:
            nb_id: Notebook id.
            prompt: Prompt.
            source_ids: Sources.

        Returns:
            Markdown.

        Raises:
            Exception: The configured first failure.
        """
        if self.fail_first is not None:
            exc, self.fail_first = self.fail_first, None
            raise exc
        self.asked.append(prompt)
        return "## 1. Bibliographic Citation (APA 7th)\n- review"


def _item(key: str, **kw: Any) -> TrackedItem:
    """A downloaded literature item.

    Args:
        key: Item key.
        **kw: Field overrides.

    Returns:
        TrackedItem.
    """
    base = TrackedItem(key=key, input=key, reference=None, apa=f"{key} (2024).", status=ItemStatus.DOWNLOADED)
    return replace(base, **kw)


class NotebookServiceTest(unittest.TestCase):
    """Sync, query, review and the quota wait of LiteratureNotebookService."""

    def setUp(self) -> None:
        """Temp data folder with two PDFs."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data = Path(tmp.name)
        self.cfg = AppConfig(data_dir=data, database_url=f"sqlite:///{data / 'a.db'}", log_to_file=False)
        self.cfg.literature_dir.mkdir(parents=True, exist_ok=True)
        for name in ("Smith2024.pdf", "already.pdf"):
            (self.cfg.literature_dir / name).write_bytes(b"%PDF-1.4 x")
        self.repo = FakeRepo(
            [
                _item("Smith2024", file="Smith2024.pdf"),
                _item("Already", file="already.pdf"),
                _item("NoPdf"),
            ]
        )
        self.manager = LiteratureManager(self.cfg, self.repo, course_repo=None)  # type: ignore[arg-type]
        self.prefs = FakePrefs()

    def _service(self, client: FakeNotebook) -> LiteratureNotebookService:
        """Service on the fakes.

        Args:
            client: Fake notebook client.

        Returns:
            Service.
        """
        return LiteratureNotebookService(client, self.manager, self.prefs)  # type: ignore[arg-type]

    def test_sync_creates_notebook_once_and_reuses_ready_sources(self) -> None:
        """First sync creates the notebook, uploads only the new PDF, and links the ready one."""
        client = FakeNotebook()
        svc = self._service(client)
        result = asyncio.run(svc.sync_pdfs())
        self.assertEqual(result["notebook_id"], "nb-1")
        self.assertEqual(client.uploaded, ["Smith2024.pdf"])
        self.assertEqual(self.repo.items["Already"].source_id, "src-already")
        self.assertEqual(result["synced_count"], 2)
        asyncio.run(svc.sync_pdfs())
        self.assertEqual((client.created, client.uploaded), (1, ["Smith2024.pdf"]))
        self.assertEqual(self.prefs.values[PREF_KEY_NOTEBOOK_ID], "nb-1")
        self.assertIn("nb-1", svc.get_status()["notebook_url"])

    def test_query_and_review_writes_markdown_file(self) -> None:
        """A review is generated with the APA in the prompt and saved next to the PDF."""
        client = FakeNotebook()
        svc = self._service(client)
        self.assertEqual(asyncio.run(svc.query("memory"))["answer"], "A: memory")
        item = asyncio.run(svc.generate_review("Smith2024"))
        self.assertIn("review", item.review_markdown)
        self.assertIn("Smith2024 (2024).", client.asked[0])
        saved = self.manager.resolve_target_dir(item) / "reviews" / "Smith2024_Literature_Review.md"
        self.assertTrue(saved.is_file())
        self.assertIs(asyncio.run(svc.generate_review("Smith2024")).review_markdown, item.review_markdown)

    def test_review_errors_are_typed(self) -> None:
        """Unknown key is NotFound; an item without a PDF is a Conflict."""
        svc = self._service(FakeNotebook())
        with self.assertRaises(NotFoundError):
            asyncio.run(svc.generate_review("Nope"))
        with self.assertRaises(ConflictError):
            asyncio.run(svc.generate_review("NoPdf"))

    def test_missing_reviews_wait_on_quota_then_continue(self) -> None:
        """A quota error waits and retries the same item; other errors are reported, not retried."""
        messages: list[str] = []
        svc = self._service(FakeNotebook(fail_first=QuotaExceededError("quota")))
        report = asyncio.run(svc.generate_missing_reviews(quota_wait_seconds=0, progress_cb=messages.append))
        self.assertEqual(sorted(report["generated"]), ["Already", "Smith2024"])
        self.assertTrue(any("額度" in m for m in messages))
        svc2 = self._service(FakeNotebook(fail_first=RuntimeError("HTTP 429 Too Many Requests")))
        self.repo.items = {k: replace(v, review_markdown="") for k, v in self.repo.items.items()}
        self.assertEqual(
            len(asyncio.run(svc2.generate_missing_reviews(quota_wait_seconds=0))["generated"]), 2
        )
        svc3 = self._service(FakeNotebook(fail_first=RuntimeError("broken")))
        self.repo.items = {k: replace(v, review_markdown="") for k, v in self.repo.items.items()}
        report3 = asyncio.run(svc3.generate_missing_reviews(quota_wait_seconds=0))
        self.assertEqual(len(report3["errors"]), 1)


class _Store:
    """PDF store where every reference is already on disk."""

    def __init__(self, folder: Path) -> None:
        """Remember the folder.

        Args:
            folder: Target folder.
        """
        self.folder = folder

    def set_aside(self, key: str) -> None:
        """Nothing to set aside.

        Args:
            key: Reference key.
        """

    def existing(self, key: str) -> Path:
        """Pretend the PDF exists.

        Args:
            key: Reference key.

        Returns:
            Path of the PDF.
        """
        path = self.folder / f"{key}.pdf"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"%PDF-1.4 x")
        return path


class _Runtime:
    """Literature runtime without network: a fixed resolver and an always-present store."""

    def __init__(self, resolver: Any) -> None:
        """Keep the resolver.

        Args:
            resolver: WorkResolver fake.
        """
        self.resolver = resolver
        self.batches: list[bool] = []

    def open_batch_context(self, stack: ExitStack, need_browser: bool, interactive: bool) -> Any:
        """No client or browser.

        Args:
            stack: Exit stack.
            need_browser: Whether a browser was asked for.
            interactive: Ignored.

        Returns:
            (client, browser, resolver).
        """
        self.batches.append(need_browser)
        return None, None, self.resolver

    def build_sources(self, folder: Path, client: Any, browser: Any, progress_cb: Any) -> Sources:
        """Sources whose store already has every PDF.

        Args:
            folder: Target folder.
            client: HTTP client.
            browser: Browser.
            progress_cb: Progress callback.

        Returns:
            Sources.
        """
        return Sources(open_access=None, http=None, publishers=(), store=_Store(folder))  # type: ignore[arg-type]


class _Resolver:
    """Every input resolves to a DOI work."""

    def by_doi(self, doi: str) -> Any:
        """Nothing by DOI.

        Args:
            doi: DOI.

        Returns:
            None.
        """
        return None

    def search(self, query: str, rows: int = 5) -> list[Any]:
        """No matches.

        Args:
            query: Query.
            rows: Rows.

        Returns:
            Empty list.
        """
        return []


class ManagerBatchTest(unittest.TestCase):
    """process_items: selection, identify-only, download path and reidentify."""

    def setUp(self) -> None:
        """Manager on a fake repo and runtime."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data = Path(tmp.name)
        self.cfg = AppConfig(data_dir=data, database_url=f"sqlite:///{data / 'a.db'}", log_to_file=False)
        ref = Reference(key="Ready", citation="Ready (2024).", doi="10.1/x")
        self.repo = FakeRepo(
            [
                _item("Ready", reference=ref, status=ItemStatus.PENDING),
                _item("Done", reference=ref, status=ItemStatus.DOWNLOADED, file="Done.pdf"),
            ]
        )
        self.runtime = _Runtime(_Resolver())
        self.mgr = LiteratureManager(self.cfg, self.repo, None, runtime=self.runtime)  # type: ignore[arg-type]
        self.mgr.identify_item = lambda item, resolver=None: item  # type: ignore[method-assign]

    def test_pending_items_are_downloaded(self) -> None:
        """Only pending items are picked; the store already has the PDF, so it is recorded."""
        progress: list[tuple[int, str]] = []
        out = self.mgr.process_items(
            ProcessBatchOptions(
                progress_cb=lambda i, n, key, step: progress.append((i, key)), no_browser=True
            )
        )
        self.assertEqual([i.key for i in out], ["Ready"])
        self.assertEqual(self.repo.items["Ready"].file, "Ready.pdf")
        self.assertEqual(progress, [(0, "Ready")])
        self.assertEqual(self.runtime.batches, [False])

    def test_identify_only_and_explicit_keys(self) -> None:
        """identify_only never downloads; explicit keys pick finished items too."""
        out = self.mgr.process_items(ProcessBatchOptions(keys=["Done"], identify_only=True, no_browser=True))
        self.assertEqual([i.key for i in out], ["Done"])
        self.assertEqual(self.repo.items["Ready"].file, "")

    def test_no_runtime_or_targets_returns_empty(self) -> None:
        """Without a runtime nothing runs."""
        bare = LiteratureManager(self.cfg, self.repo, None)  # type: ignore[arg-type]
        self.assertEqual(bare.process_items(), [])
        self.assertEqual(self.mgr.process_items(ProcessBatchOptions(keys=["missing"])), [])

    def test_reidentify_resets_item(self) -> None:
        """Reidentify replaces the input and clears the reference; unknown key gives None."""
        updated = self.mgr.reidentify_item("Ready", "  New title  ")
        assert updated is not None
        self.assertEqual((updated.input, updated.reference), ("New title", None))
        self.assertIsNone(self.mgr.reidentify_item("missing", "x"))


if __name__ == "__main__":
    unittest.main()
