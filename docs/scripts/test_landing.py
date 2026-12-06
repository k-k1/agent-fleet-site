"""Regression tests for the wording of guide landing cards."""

import unittest

from to_starlight import LandingError, _predicate, landing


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


class LandingTests(unittest.TestCase):
    # Both README formats use the same roles and link targets after link rewriting.
    BODY = """{lead}

| Role | Guide | Covers |
|---|---|---|
| Member | [Using Agent Fleet]({base}user/) | Run sessions |
| Team administrator | [Team admin]({base}admin/) | Manage members |
| Deployment administrator | [Self-hosting]({base}operate/) | Install Agent Fleet |

{reference}

{releases}

{no_terminal}

{console}
"""
    LABELS = {
        topic: {"en": english, "ja": japanese}
        for topic, english, japanese in (
            ("user", "Using Agent Fleet", "使いかた"),
            ("admin", "Team admin", "チーム管理"),
            ("operate", "Self-hosting", "セルフホスト"),
            ("ref", "Reference", "リファレンス"),
            ("releases", "Release notes", "リリースノート"),
        )
    }

    EN_RELEASE = (
        "If you are new, start with {link}.",
        "Otherwise, start wherever you fit.",
        "If you would rather never open a terminal, {link} is the short way round.",
        "**The [Reference](/docs/ref/)** documents feature support.",
    )
    EN_CANDIDATE = (
        "If you are new to Agent Fleet, start with {link}.",
        "Select the guide for your role.",
        "To use Agent Fleet through chat and file views without opening a terminal, see {link}.",
        "The [**Reference**](/docs/ref/) documents feature support.",
    )
    JA_RELEASE = (
        "はじめて使うなら {link} から読み始めてください。",
        "それ以外は、自分に当てはまるところから読み始めてください。",
        "ターミナルを一度も開かずに使いたい方は、{link} が近道です。",
        "**[リファレンス](/docs/ja/ref/)** では、対応機能を確認できます。",
    )
    JA_CANDIDATE = (
        "初めて利用する場合は、{link}から読み始めてください。",
        "目的に応じてガイドを選択してください。",
        "ターミナルを使わずにチャットと閲覧機能だけで利用する場合は、{link}を参照してください。",
        "[**リファレンス**](/docs/ja/ref/)では対応機能を確認できます。",
    )

    def render(self, lang, case):
        first, next_sentence, no_terminal, reference = case
        base = "/docs/ja/" if lang == "ja" else "/docs/"
        first = first.format(link=f"[Overview]({base}user/start/overview/)")
        no_terminal = no_terminal.format(link=f"[Using chat]({base}user/start/without-terminal/)")
        releases = (
            "**The [release history](/docs/ref/releases/)** lists changes by release."
            if lang == "en"
            else "**[更新履歴](/docs/ja/ref/releases/)** は変更内容を確認できます。"
        )
        body = self.BODY.format(
            base=base,
            lead=f"{first}\n{next_sentence}".strip(),
            reference=reference,
            releases=releases,
            no_terminal=no_terminal,
            console="Open the guide from the Console.",
        )
        return landing(lang, "Agent Fleet", body, self.LABELS)

    def test_released_and_candidate_readmes(self):
        cases = (
            ("en", self.EN_RELEASE, "Start wherever you fit.", "Feature support."),
            ("en", self.EN_CANDIDATE, "Select the guide for your role.", "Feature support."),
            ("ja", self.JA_RELEASE, "自分に当てはまるところから読み始めてください。", "対応機能を確認できます。"),
            ("ja", self.JA_CANDIDATE, "目的に応じてガイドを選択してください。", "対応機能を確認できます。"),
        )
        for lang, case, tagline, reference in cases:
            with self.subTest(lang=lang, first_time=case[0]):
                page = self.render(lang, case)
                base = "/docs/ja/" if lang == "ja" else "/docs/"
                self.assertIn(f'tagline: "{tagline}"', page)
                self.assertIn(f'text: "Overview"\n      link: "{base}user/start/overview/"', page)
                self.assertIn(f'text: "Using chat"\n      link: "{base}user/start/without-terminal/"', page)
                self.assertIn(f'description={{"{reference}"}}', page)

    def test_first_time_link_alone_is_not_a_tagline(self):
        first, _, no_terminal, reference = self.EN_CANDIDATE
        with self.assertRaisesRegex(LandingError, "nothing besides the pointer"):
            self.render("en", (first, "", no_terminal, reference))
