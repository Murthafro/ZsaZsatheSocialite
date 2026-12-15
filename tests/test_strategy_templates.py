import re
import unittest
from html import unescape
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = {"ig", "stack", "tt", "ys", "li"}


class Template(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.links = []
        self.ids = []
        self.surfaces = set()
        self.tiles = 0
        self.dependencies = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a":
            self.links.append(attributes["href"])
        if "id" in attributes:
            self.ids.append(attributes["id"])
        if "data-surface" in attributes:
            self.surfaces.add(attributes["data-surface"])
        if "tile" in attributes.get("class", "").split():
            self.tiles += 1
        if tag in {"script", "iframe", "link", "object"} or "src" in attributes:
            self.dependencies.append(tag)


class StrategyTests(unittest.TestCase):
    def test_illustrated_editions_preserve_strategy_and_link_to_private_guide(self):
        for stem, optional in (
            ("ai-avatar-brand-strategy", {"x", "threads"}),
            ("real-footage-brand-strategy", {"wide"}),
        ):
            with self.subTest(stem=stem):
                markdown = ROOT / "templates" / (stem + ".template.md")
                html = ROOT / "templates/html" / (stem + ".template.html")
                source = markdown.read_text(encoding="utf-8")
                output = html.read_text(encoding="utf-8")
                parsed = Template(output)
                actual_headings = set(map(unescape, re.findall(r"<h[1-6][^>]*>([^<]+)</h[1-6]>", output)))
                expected_headings = set(re.findall(r"^#{1,6} (.+)$", source, re.MULTILINE))
                self.assertLessEqual(expected_headings, actual_headings)
                self.assertIn("../../brand/brand.html", parsed.links)
                self.assertIn("](../brand/brand.html)", source)
                self.assertEqual(parsed.surfaces, PLATFORMS | optional)
                self.assertEqual(parsed.tiles, 15)
                self.assertEqual(parsed.dependencies, [])
                self.assertEqual(len(set(parsed.ids)), len(parsed.ids))
                for link in parsed.links:
                    if link.startswith("#"):
                        self.assertIn(link[1:], parsed.ids)
                    elif link != "../../brand/brand.html":
                        self.assertTrue((html.parent / link).is_file(), link)

    def test_intake_links_and_round_prefill(self):
        for path, link in (
            ("README.md", "brand/brand.html"),
            ("SETUP.md", "brand/brand.html"),
            ("AGENTS.md", "brand/brand.html"),
            ("templates/01-onboarding-interview.md", "../brand/brand.html"),
        ):
            with self.subTest(path=path):
                text = (ROOT / path).read_text(encoding="utf-8")
                self.assertIn(f"]({link})", text)
        interview = (ROOT / "templates/01-onboarding-interview.md").read_text(encoding="utf-8")
        rounds = re.split(r"^## Round \d+ ", interview, flags=re.MULTILINE)[1:]
        self.assertEqual(len(rounds), 9)
        self.assertTrue(all("**May prefill:**" in item for item in rounds))


if __name__ == "__main__":
    unittest.main()
