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

    def test_connector_onboarding_is_linked_from_the_intake_flow(self):
        for path, link in (
            ("README.md", "templates/06-connectors-onboarding.md"),
            ("SETUP.md", "templates/06-connectors-onboarding.md"),
            ("AGENTS.md", "templates/06-connectors-onboarding.md"),
            ("prompts/interview-kickoff.md", "../templates/06-connectors-onboarding.md"),
            ("templates/01-onboarding-interview.md", "06-connectors-onboarding.md"),
        ):
            with self.subTest(path=path):
                entry = ROOT / path
                self.assertIn(f"]({link})", entry.read_text(encoding="utf-8"))
                self.assertTrue((entry.parent / link).is_file())

    def test_creative_tool_selection_is_linked_from_round_seven(self):
        picker = ROOT / "templates/07-creative-tool-selection.md"
        self.assertTrue(picker.is_file())
        for path, link in (
            ("README.md", "templates/07-creative-tool-selection.md"),
            ("SETUP.md", "templates/07-creative-tool-selection.md"),
            ("AGENTS.md", "templates/07-creative-tool-selection.md"),
            ("prompts/interview-kickoff.md", "../templates/07-creative-tool-selection.md"),
        ):
            with self.subTest(path=path):
                self.assertIn(f"]({link})", (ROOT / path).read_text(encoding="utf-8"))
        self.assertIn("templates/07-creative-tool-selection.md", (ROOT / "MANIFEST.md").read_text(encoding="utf-8"))
        interview = (ROOT / "templates/01-onboarding-interview.md").read_text(encoding="utf-8")
        round_seven = interview.split("## Round 7", 1)[1].split("## Round 8", 1)[0]
        self.assertIn("](07-creative-tool-selection.md)", round_seven)
        self.assertIn("deferred status", round_seven)

    def test_creative_tool_selection_compares_costs_and_handles_deferral(self):
        guide = (ROOT / "templates/07-creative-tool-selection.md").read_text(encoding="utf-8")
        for provider, capability, price in (
            ("Hedra", "Talking character", "Play Basic ~$"),
            ("HeyGen", "Scripted talking-head", "Creator ~$"),
            ("Higgsfield", "Cinematic image-to-video", "Starter ~$"),
            ("Nano Banana (Google Gemini)", "does not generate a speaking video", "Google AI Pro ~$"),
        ):
            with self.subTest(provider=provider):
                row = next((line for line in guide.splitlines() if line.startswith(f"| {provider} |")), "")
                self.assertIn(capability, row)
                self.assertIn(price, row)
        self.assertIn("Verify live pricing", guide)
        self.assertIn("For Real-Footage / Personal, start with the owner's existing editor", guide)
        self.assertIn("hold anything that depends on the unchosen tool", guide)
        self.assertIn("Do not request credentials", guide)
        self.assertIn("**Private record:**", guide)

    def test_connector_onboarding_covers_choice_and_unverified_destinations(self):
        guide = (ROOT / "templates/06-connectors-onboarding.md").read_text(encoding="utf-8")
        for outcome, instructions in (
            ("choice", ("Zernio or Blotato", "Zernio dashboard", "Blotato dashboard")),
            ("verified", ("exact connector account ID", "private allowlist", "Do not send or schedule a test post")),
            ("deferred", ("hasn't chosen one", "does not prevent eligible drafts")),
            ("blocked", ("disconnected, mismatched or the format is unsupported", "leave that destination disabled")),
        ):
            with self.subTest(outcome=outcome):
                for instruction in instructions:
                    self.assertIn(instruction, guide)


if __name__ == "__main__":
    unittest.main()
