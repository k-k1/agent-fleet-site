"""Regression tests for the wording of guide landing cards."""

import unittest

from to_starlight import _predicate


class ShelfDescriptionTests(unittest.TestCase):
    def test_japanese_reference_opening(self):
        text = "使える機能を確認できます。"
        for title in ("**[リファレンス](/docs/ja/ref/)**", "[**リファレンス**](/docs/ja/ref/)"):
            for opening in (" は", " では、", "では"):
                with self.subTest(title=title, opening=opening):
                    self.assertEqual(_predicate(title + opening + text, "ja"), text)

    def test_english_reference_opening(self):
        for title in ("**The [Reference](/docs/ref/)**", "The [**Reference**](/docs/ref/)"):
            with self.subTest(title=title):
                self.assertEqual(_predicate(title + " documents supported features.", "en"), "Supported features.")
