"""SPEC-033 R6 / S5: Gemini model picker and response-details model reading on a fake page."""

from __future__ import annotations

import logging
import unittest
from typing import Any

from notebooklm_batch_studio.adapters.gemini import model_controls as mc

logger = logging.getLogger(__name__)


class FakeLocator:
    """Locator over a selector table: `present` selectors exist and are visible."""

    def __init__(self, page: FakePage, sel: str) -> None:
        """Bind to a selector.

        Args:
            page: Owning fake page.
            sel: CSS selector.
        """
        self.page, self.sel = page, sel

    @property
    def first(self) -> FakeLocator:
        """First match (same object).

        Returns:
            Self.
        """
        return self

    @property
    def last(self) -> FakeLocator:
        """Last match (same object).

        Returns:
            Self.
        """
        return self

    def locator(self, sel: str) -> FakeLocator:
        """Nested lookup.

        Args:
            sel: CSS selector.

        Returns:
            Locator.
        """
        return FakeLocator(self.page, sel)

    def count(self) -> int:
        """1 when present.

        Returns:
            Match count.
        """
        return 1 if any(key in self.sel for key in self.page.present) else 0

    def is_visible(self) -> bool:
        """Visible when present.

        Returns:
            Visibility.
        """
        return self.count() > 0

    def click(self, timeout: int = 0) -> None:
        """Record a click.

        Args:
            timeout: Ignored.
        """
        self.page.clicks.append(self.sel)

    def inner_text(self) -> str:
        """Text for this selector.

        Returns:
            Text.
        """
        return self.page.texts.get(self.sel, "")

    def get_attribute(self, name: str) -> str | None:
        """aria-label fallback.

        Args:
            name: Attribute name.

        Returns:
            Value.
        """
        return self.page.texts.get(f"{self.sel}@{name}")


class FakeKeyboard:
    """Records key presses."""

    def __init__(self, fail: bool = False) -> None:
        """Set up.

        Args:
            fail: Raise on press.
        """
        self.keys: list[str] = []
        self.fail = fail

    def press(self, key: str) -> None:
        """Record or fail.

        Args:
            key: Key name.

        Raises:
            RuntimeError: When configured to fail.
        """
        if self.fail:
            raise RuntimeError("page closed")
        self.keys.append(key)


class FakePage:
    """Page whose elements are listed in `present` (substring match on the selector)."""

    def __init__(self, present: set[str], texts: dict[str, str] | None = None) -> None:
        """Set up.

        Args:
            present: Selector fragments that exist.
            texts: Selector -> inner text.
        """
        self.present, self.texts = present, texts or {}
        self.clicks: list[str] = []
        self.keyboard = FakeKeyboard()

    def locator(self, sel: str) -> FakeLocator:
        """Locator for a selector.

        Args:
            sel: CSS selector.

        Returns:
            Locator.
        """
        return FakeLocator(self, sel)


SELECTORS = {
    "model_selector": "#picker",
    "more_actions_button": ".more",
    "response_details_menu_item": ".details-item",
    "response_details_panel": ".panel",
    "response_details_close_button": ".close",
}


class FakeDriver:
    """GeminiWebDriver stand-in."""

    def __init__(self, page: FakePage, selectors: dict[str, str] | None = None) -> None:
        """Set up.

        Args:
            page: Fake page.
            selectors: Selector table.
        """
        self.page = page
        self.selectors = SELECTORS if selectors is None else selectors

    def _pause(self, ms: int, label: str) -> None:
        """No waiting in tests.

        Args:
            ms: Milliseconds.
            label: Label.
        """


class SelectModelTest(unittest.TestCase):
    """select_model and the thinking level."""

    def test_switches_model_and_thinking_level(self) -> None:
        """Both menu items are clicked when they exist."""
        page = FakePage({"#picker", "3.1 Pro", "High"})
        mc.select_model(FakeDriver(page), "3.1 Pro", "High")
        self.assertTrue(any("3.1 Pro" in c for c in page.clicks))
        self.assertTrue(any("High" in c for c in page.clicks))

    def test_missing_item_closes_menu_and_missing_picker_does_nothing(self) -> None:
        """No matching item: the picker is clicked again to close; no picker or name: nothing."""
        page = FakePage({"#picker"})
        mc.select_model(FakeDriver(page), "9.9 Ultra")
        self.assertEqual(page.clicks, ["#picker", "#picker"])
        empty = FakePage(set())
        mc.select_model(FakeDriver(empty), "3.1 Pro")
        mc.select_model(FakeDriver(empty), "")
        mc.select_model(FakeDriver(empty, {}), "3.1 Pro")
        self.assertEqual(empty.clicks, [])

    def test_menu_text_with_aria_fallback(self) -> None:
        """The picker text is read; an empty text falls back to aria-label."""
        page = FakePage({"#picker"}, {"#picker": "", "#picker@aria-label": "Gemini 3.1 Pro"})
        self.assertEqual(mc.get_current_model_menu_text(page, SELECTORS), "Gemini 3.1 Pro")
        self.assertEqual(mc.get_current_model_menu_text(page, {}), "")
        self.assertEqual(mc.get_current_model_menu_text(FakePage(set()), SELECTORS), "")


class ReadModelTest(unittest.TestCase):
    """read_model_from_scope through the response-details panel."""

    def test_reads_model_name_from_panel(self) -> None:
        """'Used 3.1 Pro' in the panel gives the model; the close button is clicked."""
        page = FakePage({".more", ".details-item", ".panel", ".close"}, {".panel": "Used 3.1 Pro\nother"})
        self.assertEqual(mc.read_model_from_scope(FakeDriver(page), page.locator("scope")), "3.1 Pro")
        self.assertIn(".close", page.clicks)

    def test_unknown_when_panel_missing_or_unparsable(self) -> None:
        """Missing menu items, unreadable text and missing selectors all give 'unknown'."""
        no_more = FakePage(set())
        self.assertEqual(mc.read_model_from_scope(FakeDriver(no_more), no_more.locator("s")), "unknown")
        no_item = FakePage({".more"})
        self.assertEqual(mc.read_model_from_scope(FakeDriver(no_item), no_item.locator("s")), "unknown")
        self.assertEqual(no_item.keyboard.keys, ["Escape"])
        odd = FakePage({".more", ".details-item", ".panel"}, {".panel": "no model here"})
        self.assertEqual(
            mc.read_model_from_scope(
                FakeDriver(odd, {**SELECTORS, "response_details_close_button": ""}), odd.locator("s")
            ),
            "unknown",
        )
        self.assertEqual(mc.read_model_from_scope(FakeDriver(odd, {}), odd.locator("s")), "unknown")

    def test_errors_are_logged_not_raised(self) -> None:
        """A failing click and a failing Escape still return 'unknown'."""
        page = FakePage({".more"})
        page.keyboard = FakeKeyboard(fail=True)

        def boom(timeout: int = 0) -> None:
            """Fail the click.

            Args:
                timeout: Ignored.

            Raises:
                RuntimeError: Always.
            """
            raise RuntimeError("detached")

        scope: Any = page.locator("s")
        driver = FakeDriver(page)
        original = FakeLocator.click
        FakeLocator.click = lambda self, timeout=0: boom(timeout)  # type: ignore[method-assign]
        try:
            with self.assertLogs(mc.logger, level="WARNING"):
                self.assertEqual(mc.read_model_from_scope(driver, scope), "unknown")
        finally:
            FakeLocator.click = original  # type: ignore[method-assign]


if __name__ == "__main__":
    unittest.main()
