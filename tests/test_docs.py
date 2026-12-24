"""Keep the two first-run paths aligned. Never execute user-facing commands here."""

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def commands(page):
    return re.findall(r"(?:^|`)((?:python |py -3 )[^`\n]+?)(?=`|$)", page, re.MULTILINE)


class DocumentationTests(unittest.TestCase):
    def test_same_commands_in_both_languages(self):
        main = read("README.md")
        ru, en = main.split('<a id="en"></a>')
        pairs = {"home": (ru, en), "api": (read("README.ru.md"), read("README.en.md"))}
        for guide in ("START_HERE", "AI", "MADVR_TUI"):
            pairs[guide] = read(f"docs/{guide}.md"), read(f"docs/{guide}.en.md")
        for name, (ru, en) in pairs.items():
            with self.subTest(guide=name):
                self.assertTrue(commands(ru))
                self.assertEqual(commands(ru), commands(en))

    def test_local_links(self):
        for path in [*ROOT.glob("README*.md"), *(ROOT / "docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if link.startswith(("https://", "http://")):
                    continue
                file, _, anchor = link.partition("#")
                target = path.parent / file if file else path
                with self.subTest(page=path.name, link=link):
                    self.assertTrue(target.exists())
                    if anchor:
                        self.assertIn(f'<a id="{anchor}">', target.read_text(encoding="utf-8"))
