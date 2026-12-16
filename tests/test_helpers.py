import json
import subprocess
import sys
import unittest
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.check_format import check
from scripts.leak_audit import audit
from scripts.publishing_adapter import BlotatoStub, checked_preview, exact_digest


ROOT = Path(__file__).resolve().parents[1]


class PublishingTests(unittest.TestCase):
    def setUp(self):
        now = datetime.now(timezone.utc)
        self.account = "sample-" + str(123)
        self.post = {
            "post_id": "example-post",
            "version": "draft-version",
            "strategy_revision": "example-strategy",
            "platform": "instagram",
            "account_id": self.account,
            "scheduled_at": (now + timedelta(days=1)).isoformat(),
            "asset_sha256": ["a" * 64, "b" * 64],
            "caption": "Synthetic test text.",
            "cta": "Read the guide.",
            "destination": "",
        }
        self.approval = {
            "decision": "approve",
            "approver": "Synthetic test approver",
            "approved_at": now.isoformat(),
            "post_sha256": exact_digest(self.post),
        }
        self.allowlist = {"accounts": [{
            "platform": "instagram", "account_id": self.account, "enabled": True,
        }]}

    def preview(self):
        return checked_preview(BlotatoStub(), self.post, self.approval, self.allowlist)

    def test_allowed_exact_post_returns_offline_result(self):
        result = self.preview()
        self.assertEqual(result["status"], "dry-run")
        self.assertEqual(result["key"], self.approval["post_sha256"])

    def test_every_payload_change_requires_reapproval(self):
        original = deepcopy(self.post)
        changes = {
            "post_id": "other", "version": "edited", "strategy_revision": "new",
            "platform": "tiktok", "account_id": "other-" + str(456),
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            "asset_sha256": list(reversed(original["asset_sha256"])),
            "caption": "An edit.", "cta": "A new next step.",
            "destination": "changed-destination",
        }
        self.allowlist["accounts"].extend([
            {"platform": "tiktok", "account_id": self.account, "enabled": True},
            {"platform": "instagram", "account_id": changes["account_id"], "enabled": True},
        ])
        for field, value in changes.items():
            with self.subTest(field=field):
                self.post = {**original, field: value}
                with self.assertRaisesRegex(ValueError, "exact post approval"):
                    self.preview()

    def test_denies_unknown_disabled_and_cross_platform_accounts(self):
        original = self.allowlist["accounts"][0]
        for account in (
            {**original, "account_id": "different"}, {**original, "enabled": False},
            {**original, "platform": "tiktok"},
        ):
            with self.subTest(account=account):
                self.allowlist["accounts"] = [account]
                with self.assertRaisesRegex(ValueError, "not explicitly enabled"):
                    self.preview()

    def test_denies_missing_approval_and_stale_slot(self):
        self.approval["decision"] = "skip"
        with self.assertRaisesRegex(ValueError, "exact post approval"):
            self.preview()
        self.post["scheduled_at"] = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(ValueError, "no longer in the future"):
            self.preview()

    def test_cli_defaults_to_dry_run_and_never_goes_live(self):
        with TemporaryDirectory() as folder:
            command = [sys.executable, str(ROOT / "scripts/publishing_adapter.py")]
            for flag, data in (
                ("post", self.post), ("approval", self.approval), ("allowlist", self.allowlist),
            ):
                path = Path(folder) / (flag + ".json")
                path.write_text(json.dumps(data), encoding="utf-8")
                command.extend(["--" + flag, str(path)])
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            status = json.loads(result.stdout)["status"]
            print("Publishing adapter CLI:", status)
            self.assertEqual(status, "dry-run")
            self.assertNotIn(self.account, result.stdout)
            live = subprocess.run(command + ["--live"], capture_output=True, text=True)
            self.assertNotEqual(live.returncode, 0)


class FormatTests(unittest.TestCase):
    def test_per_channel_video_and_bad_timing_or_head(self):
        sample = json.loads((ROOT / "config/format.example.json").read_text(encoding="utf-8"))
        for platform in ("instagram", "tiktok", "youtube", "linkedin"):
            with self.subTest(platform=platform):
                self.assertEqual(check({**sample, "platform": platform, "text_boxes": [[120, 300, 700, 370]]}), [])
        broken = {
            **sample, "head_box": [10, 10, 100, 200], "text_boxes": [[1, 1, 12, 12]],
            "moving_frame_one": False, "hook_hold_seconds": 4,
        }
        self.assertEqual(len(check(broken)), 4)

    def test_carousel_requires_continuity_and_is_not_a_short(self):
        sample = {
            "platform": "instagram", "format": "carousel", "width": 1080, "height": 1350,
            "text_boxes": [], "head_present": False,
        }
        self.assertTrue(check(sample))
        self.assertEqual(check({**sample, "outfit_continuity": "confirmed"}), [])
        self.assertTrue(check({**sample, "platform": "youtube", "outfit_continuity": "confirmed"}))


class LeakTests(unittest.TestCase):
    def test_brand_guide_and_its_dependencies_are_private(self):
        entries = [
            ("brand/README.md", b"setup"),
            ("brand/brand.html", b"neutral-looking guide"),
            ("brand/assets/style.css", b"neutral-looking styles"),
            ("mock.html", ("data:" + "image/png;base64,placeholder").encode()),
        ]
        self.assertEqual(len(audit(entries, ["forbidden"])[1]), 3)

    def test_public_repo_link_exception_is_exact_and_scoped(self):
        url = "https:" + "//github.com/public-owner/example"
        line = url.encode()
        terms = ["public-owner", "example"]
        approved = [("README.md", line), ("SETUP.md", line)]
        self.assertEqual(audit(approved, terms, url), (2, []))
        self.assertEqual(len(audit(approved, terms)[1]), 2)
        for path, content in (
            ("templates/README.md", line),
            ("AGENTS.md", line),
            ("README.md", line + b" extra"),
            ("README.md", b"git clone " + line),
            ("README.md", line.replace(b"public-owner", b"PUBLIC-OWNER")),
            ("README.md", line + b"\n" + line),
            ("README.md", line + b"\n" + b"public-owner"),
        ):
            with self.subTest(path=path, content=content):
                self.assertEqual(len(audit([(path, content)], terms, url)[1]), 1)

    def test_public_repo_link_exception_rejects_invalid_urls(self):
        url = "https:" + "//github.com/public-owner/example"
        for invalid_url in ("", url + "/tree/main", url + "?private=value"):
            with self.subTest(url=invalid_url):
                with self.assertRaises(ValueError):
                    audit([("README.md", url.encode())], ["forbidden"], invalid_url)

    def test_clean_files_and_redacted_findings(self):
        terms = ["example-forbidden-name"]
        self.assertEqual(audit([("blank.md", b"[BRAND_NAME]")], terms), (1, []))
        findings = audit([
            ("EXAMPLE-FORBIDDEN-NAME.md", b"Clean text"),
            ("text.md", ("https" + "://" + "local.test").encode()),
            ("opaque", b"\xff"),
        ], terms)[1]
        self.assertEqual(len(findings), 3)
        self.assertNotIn(terms[0], " ".join(findings).lower())


if __name__ == "__main__":
    unittest.main()
