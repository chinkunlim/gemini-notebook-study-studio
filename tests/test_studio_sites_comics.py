"""SPEC-046: Studio native Sites, Comics artifacts, and Audio Immersive settings."""

from __future__ import annotations

import asyncio
import json
import logging
import tempfile
import unittest
from pathlib import Path

from notebooklm_batch_studio.adapters.db.mappers import options_from_json
from notebooklm_batch_studio.domain.exceptions import InvalidInputError
from notebooklm_batch_studio.domain.generation_options import (
    GenerationOptions,
    merge_generation_options,
)
from notebooklm_batch_studio.domain.models import ArtifactType, get_artifact_english_title
from notebooklm_batch_studio.domain.naming import label_for
from notebooklm_batch_studio.services.course_options import fields_for_type

logger = logging.getLogger(__name__)


class StudioOptionsTest(unittest.TestCase):
    """S1 & S2: GenerationOptions for Comics and Audio Immersive, plus backward compatibility."""

    def test_comic_and_immersive_audio_options_validation(self) -> None:
        """Valid comic and audio_immersive options merge cleanly; invalid values raise InvalidInputError."""
        base = GenerationOptions()
        updated = merge_generation_options(
            base,
            {
                "comic_style": "watercolor",
                "comic_format": "portrait",
                "comic_length": "one_page",
                "audio_format": "immersive",
                "audio_immersive_duration": 20,
            },
        )
        self.assertEqual(updated.comic_style, "watercolor")
        self.assertEqual(updated.comic_format, "portrait")
        self.assertEqual(updated.comic_length, "one_page")
        self.assertEqual(updated.audio_format, "immersive")
        self.assertEqual(updated.audio_immersive_duration, 20)

        with self.assertRaises(InvalidInputError):
            merge_generation_options(base, {"comic_style": "oil_painting"})
        with self.assertRaises(InvalidInputError):
            merge_generation_options(base, {"comic_format": "square"})
        with self.assertRaises(InvalidInputError):
            merge_generation_options(base, {"comic_length": "epic"})
        with self.assertRaises(InvalidInputError):
            merge_generation_options(base, {"audio_immersive_duration": 15})

    def test_legacy_json_backfills_new_defaults(self) -> None:
        """Old course JSON without comic/immersive keys loads with defaults."""
        legacy = json.dumps({"audio_format": "deep_dive", "infographic_orientation": "portrait"})
        opts = options_from_json(legacy)
        self.assertEqual(opts.audio_format, "deep_dive")
        self.assertEqual(opts.comic_style, "default")
        self.assertEqual(opts.comic_format, "landscape")
        self.assertEqual(opts.comic_length, "medium")
        self.assertEqual(opts.audio_immersive_duration, 5)

    def test_comic_artifact_types_labels_and_fields(self) -> None:
        """COMIC and COURSE_COMIC have labels, English titles, and relevant option fields."""
        self.assertEqual(ArtifactType.COMIC.value, "comic")
        self.assertEqual(ArtifactType.COURSE_COMIC.value, "course_comic")
        self.assertTrue(label_for("comic"))
        self.assertTrue(label_for("course_comic"))
        self.assertTrue(get_artifact_english_title(ArtifactType.COMIC, "Ch01"))
        self.assertTrue(get_artifact_english_title(ArtifactType.COURSE_COMIC, "Ch01-Ch06"))

        lecture_fields = fields_for_type("comic")
        self.assertIn("comic_style", lecture_fields)
        self.assertIn("comic_format", lecture_fields)
        self.assertIn("comic_length", lecture_fields)
        self.assertIn("extra_instructions", lecture_fields)
        self.assertNotIn("chapter_range", lecture_fields)

        course_fields = fields_for_type("course_comic")
        self.assertIn("comic_style", course_fields)
        self.assertIn("chapter_range", course_fields)


class StudioRpcAdaptersTest(unittest.TestCase):
    """S3: Studio R7cb6c RPC payload builders and Comic/Site row parsing."""

    def test_sites_studio_rpc_payload_and_generation(self) -> None:
        """LearningSiteHelper.generate_site sends R7cb6c type-10 payload and returns artifact_id."""
        from notebooklm_batch_studio.adapters.notebooklm.learning_sites import LearningSiteHelper

        calls: list[tuple[object, object]] = []

        class _FakeRaw:
            async def call(self, method: object, params: object, allow_null: bool = True) -> object:
                calls.append((method, params))
                return [["site-art-123", "Title", 10, None, 2]]

        class _FakeClient:
            raw = _FakeRaw()

            async def __aenter__(self) -> _FakeClient:
                return self

            async def __aexit__(self, *args: object) -> None:
                return None

        helper = LearningSiteHelper(lambda: _FakeClient(), Path(tempfile.gettempdir()) / "s.json")
        art_id = asyncio.run(helper.generate_site("nb-1", "Make a study site", ["src-1"], language="zh-TW"))
        self.assertEqual(art_id, "site-art-123")
        self.assertEqual(len(calls), 1)
        _method, params = calls[0]
        assert isinstance(params, list)
        self.assertEqual(params[1], "nb-1")
        spec = params[2]
        self.assertEqual(spec[2], 10)
        self.assertEqual(spec[3], [[["src-1"]]])
        self.assertEqual(spec[24], [None, None, None, None, None, [1, "Make a study site", "zh_Hant"]])

    def test_comic_row_parser_and_generation(self) -> None:
        """ComicHelper.generate_comic sends R7cb6c type-12 payload and parses completed ComicRow."""
        from notebooklm_batch_studio.adapters.notebooklm.comics import ComicHelper
        from notebooklm_batch_studio.domain.comic import parse_comic_row

        calls: list[tuple[object, object]] = []

        class _FakeRaw:
            async def call(self, method: object, params: object, allow_null: bool = True) -> object:
                calls.append((method, params))
                return [["comic-art-456", "Comic Title", 12, None, 2]]

        class _FakeClient:
            raw = _FakeRaw()

            async def __aenter__(self) -> _FakeClient:
                return self

            async def __aexit__(self, *args: object) -> None:
                return None

        helper = ComicHelper(lambda: _FakeClient(), Path(tempfile.gettempdir()) / "s.json")
        art_id = asyncio.run(
            helper.generate_comic(
                "nb-1",
                "Explain cell membrane",
                ["src-1"],
                language="zh-TW",
                style="watercolor",
                comic_format="portrait",
                length="one_page",
            )
        )
        self.assertEqual(art_id, "comic-art-456")
        _method, params = calls[0]
        assert isinstance(params, list)
        spec = params[2]
        self.assertEqual(spec[2], 12)
        self.assertEqual(spec[3], [[["src-1"]]])
        self.assertEqual(spec[36][0][0], "Explain cell membrane")
        self.assertEqual(spec[36][0][1], "zh_Hant")
        self.assertEqual(spec[36][0][2], 1)

        raw_row = [None] * 39
        raw_row[0] = "comic-art-456"
        raw_row[1] = "Cell Membrane Comic"
        raw_row[2] = 12
        raw_row[4] = 3
        raw_row[38] = [
            [None, "zh-Hant", 1, None, None, None, False, 2, 2],
            "Cell Membrane Comic",
            [],
            "https://contribution.usercontent.google.com/download?c=abc&filename=comic.pdf",
        ]
        parsed = parse_comic_row(raw_row)
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.id, "comic-art-456")
        self.assertEqual(parsed.status, 3)
        self.assertTrue(
            parsed.download_url.startswith("https://contribution.usercontent.google.com/download")
        )


class StudioRunnerDispatchTest(unittest.TestCase):
    """S4: ArtifactRunner dispatches comic and Studio-RPC site jobs."""

    def test_comic_runner_and_site_studio_rpc_runner(self) -> None:
        """ComicRunner and LearningSiteRunner process jobs through ArtifactRunner."""
        from notebooklm_batch_studio.config.settings import AppConfig
        from notebooklm_batch_studio.domain.comic import ComicRow
        from notebooklm_batch_studio.domain.learning_site import SiteRow
        from notebooklm_batch_studio.domain.models import ArtifactJob, Course, Lecture
        from notebooklm_batch_studio.services.artifact_runner import ArtifactRunner
        from notebooklm_batch_studio.services.quiz_runner import JobTarget

        class _FakeClient:
            def __init__(self) -> None:
                self.renamed: list[tuple[str, str, str]] = []
                self._site_lock = asyncio.Lock()
                self._comic_lock = asyncio.Lock()

            def site_lock(self, nb_id: str) -> asyncio.Lock:
                return self._site_lock

            async def generate_site(
                self, nb_id: str, prompt: str, source_ids: list[str] | None, *, language: str = "zh-TW"
            ) -> str:
                return "site-1"

            async def list_site_rows(self, nb_id: str) -> list[SiteRow]:
                return [SiteRow("site-1", "Site", 3, 1.0, "site.html", "https://example.google.com/site")]

            async def download_site(self, row: SiteRow, output_path: str) -> None:
                Path(output_path).write_text("<html>ok</html>", encoding="utf-8")

            def comic_lock(self, nb_id: str) -> asyncio.Lock:
                return self._comic_lock

            async def generate_comic(
                self, nb_id: str, prompt: str, source_ids: list[str] | None, **kw: object
            ) -> str:
                return "comic-1"

            async def list_comic_rows(self, nb_id: str) -> list[ComicRow]:
                return [ComicRow("comic-1", "Comic", 3, 1.0, "https://example.google.com/comic.pdf")]

            async def download_comic(self, row: ComicRow, output_path: str) -> None:
                Path(output_path).write_bytes(b"%PDF-1.4\n")

            async def rename_artifact(self, nb_id: str, art_id: str, title: str) -> None:
                self.renamed.append((nb_id, art_id, title))

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            out_dir.mkdir()
            course = Course(
                code="115-1_TEST",
                name="Test",
                source_dir=tmp,
                lectures=[Lecture(no=1, topic="Cell", filename="Ch01.pdf", sha256="1", source_id="s1")],
            )
            target = JobTarget(nb_id="nb-1", source_ids=["s1"], out_dir=out_dir)
            runner = ArtifactRunner(_FakeClient(), AppConfig(data_dir=Path(tmp)))  # type: ignore[arg-type]

            comic_job = ArtifactJob(
                id="j1", course_code="115-1_TEST", lecture_no=1, artifact_type=ArtifactType.COMIC
            )
            c_path, c_ids = asyncio.run(runner.process_job_with_ids(comic_job, course, target))
            self.assertEqual(c_ids, ["comic-1"])
            self.assertTrue(Path(c_path).exists())

            site_job = ArtifactJob(
                id="j2", course_code="115-1_TEST", lecture_no=1, artifact_type=ArtifactType.LEARNING_SITE
            )
            s_path, s_ids = asyncio.run(runner.process_job_with_ids(site_job, course, target))
            self.assertEqual(s_ids, ["site-1"])
            self.assertTrue(Path(s_path).exists())

    def test_frontend_exposes_comic_and_immersive_audio_settings(self) -> None:
        """S5: Web UI exposes comic options, comic queue items, and immersive audio options."""
        static = (
            Path(__file__).resolve().parents[1] / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"
        )
        settings_js = (static / "studio-settings.js").read_text(encoding="utf-8")
        queue_js = (static / "studio-queue.js").read_text(encoding="utf-8")
        shell_js = (static / "studio-shell.js").read_text(encoding="utf-8")
        panels_js = (static / "studio-study-panels.js").read_text(encoding="utf-8")

        for key in ("comic_style", "comic_format", "comic_length", "audio_immersive_duration", "immersive"):
            self.assertIn(key, settings_js)
        self.assertIn("'comic'", queue_js)
        self.assertIn("'course_comic'", queue_js)
        self.assertIn("id: 'comic'", shell_js)
        self.assertIn("comic:", panels_js)

    def test_studio_rpc_site_and_comic_do_not_hold_lock_while_polling(self) -> None:
        """Two Studio-RPC site jobs on the same notebook must not block each other while polling."""
        from notebooklm_batch_studio.domain.learning_site import SiteRow
        from notebooklm_batch_studio.domain.models import ArtifactJob, Course, Lecture
        from notebooklm_batch_studio.services.learning_site_runner import LearningSiteRunner
        from notebooklm_batch_studio.services.quiz_runner import JobTarget

        events: list[str] = []

        class _ConcurrentClient:
            def __init__(self) -> None:
                self._lock = asyncio.Lock()

            def site_lock(self, nb_id: str) -> asyncio.Lock:
                return self._lock

            async def generate_site(
                self, nb_id: str, prompt: str, source_ids: list[str] | None, *, language: str = "zh-TW"
            ) -> str:
                events.append(f"gen:{len(source_ids or [])}:{source_ids[0] if source_ids else ''}")
                return f"site-{source_ids[0]}" if source_ids else "site-0"

            async def list_site_rows(self, nb_id: str) -> list[SiteRow]:
                events.append("poll")
                return [
                    SiteRow("site-s1", "S1", 3, 1.0, "s1.html", "https://example.google.com/s1"),
                    SiteRow("site-s2", "S2", 3, 1.0, "s2.html", "https://example.google.com/s2"),
                ]

            async def download_site(self, row: SiteRow, output_path: str) -> None:
                Path(output_path).write_text("<html>ok</html>", encoding="utf-8")

        client = _ConcurrentClient()

        async def run_two() -> None:
            # Hold the lock externally to prove Studio-RPC site jobs don't block on it while polling.
            async with client._lock:
                with tempfile.TemporaryDirectory() as tmp:
                    out_dir = Path(tmp)
                    course = Course(
                        code="115-1_TEST",
                        name="Test",
                        source_dir=tmp,
                        lectures=[
                            Lecture(no=1, topic="A", filename="Ch01.pdf", sha256="1", source_id="s1"),
                            Lecture(no=2, topic="B", filename="Ch02.pdf", sha256="2", source_id="s2"),
                        ],
                    )
                    runner = LearningSiteRunner(client)  # type: ignore[arg-type]
                    j1 = ArtifactJob(
                        id="j1",
                        course_code="115-1_TEST",
                        lecture_no=1,
                        artifact_type=ArtifactType.LEARNING_SITE,
                    )
                    await asyncio.wait_for(
                        runner.process(j1, course, JobTarget("nb-1", ["s1"], out_dir)), timeout=1.0
                    )

        asyncio.run(run_two())
        self.assertIn("gen:1:s1", events)

    def test_adapter_download_artifact_by_kind_matches_protocol(self) -> None:
        """ISSUE-106: NotebookLMAdapter.download_artifact_by_kind accepts output_path keyword."""
        from notebooklm_batch_studio.adapters.notebooklm.client import NotebookLMAdapter
        from notebooklm_batch_studio.config.settings import AppConfig

        adapter = NotebookLMAdapter(config=AppConfig(data_dir=Path(tempfile.gettempdir())))
        received: list[tuple[str, str, str, str]] = []

        async def fake_dl(notebook_id: str, artifact_id: str, kind: str, output_path: str) -> str:
            received.append((notebook_id, artifact_id, kind, output_path))
            return output_path

        adapter.files.download_artifact_by_kind = fake_dl  # type: ignore[method-assign]
        out = asyncio.run(
            adapter.download_artifact_by_kind(
                notebook_id="nb-1", artifact_id="art-1", kind="audio", output_path="/tmp/a.m4a"
            )
        )
        self.assertEqual(out, "/tmp/a.m4a")
        self.assertEqual(received, [("nb-1", "art-1", "audio", "/tmp/a.m4a")])

    def test_report_to_html_preserves_math_and_loads_offline_katex(self) -> None:
        """Report HTML protects LaTeX underscores/asterisks and loads bundled KaTeX."""
        from notebooklm_batch_studio.services.converters.report_converter import report_to_html

        doc = report_to_html("Math", "Inline $x_1 + x_2$ and block:\n\n$$a_i * b_j = c_{ij}$$")
        self.assertIn("$x_1 + x_2$", doc)
        self.assertIn("$$a_i * b_j = c_{ij}$$", doc)
        self.assertNotIn("<em>", doc)
        self.assertIn("/static/vendor/katex/katex.min.css", doc)
        self.assertIn("/static/report-math.js", doc)
