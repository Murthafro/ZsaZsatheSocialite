"""Validate an exact approved post and preview routing; no network support."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol


PLATFORMS = {"instagram", "tiktok", "youtube", "linkedin"}
POST_FIELDS = {
    "post_id", "version", "strategy_revision", "platform", "account_id",
    "scheduled_at", "asset_sha256", "caption", "cta", "destination",
}


class PublishingAdapter(Protocol):
    def capabilities(self) -> dict: ...
    def preview(self, post: dict, key: str) -> dict: ...


class BlotatoStub:
    def capabilities(self) -> dict:
        return {"live": False, "scheduled": False, "status": False, "cancel": False}

    def preview(self, post: dict, key: str) -> dict:
        return {"adapter": "blotato", "status": "dry-run", "key": key}


def aware_time(value):
    if not isinstance(value, str):
        raise ValueError("expected an ISO timestamp with timezone")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.utcoffset() is None:
        raise ValueError("timestamp must include timezone")
    return result


def is_id(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9_-]+", value))


def exact_digest(post):
    payload = json.dumps(post, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def checked_preview(adapter, post, approval, allowlist):
    if not isinstance(post, dict) or set(post) != POST_FIELDS:
        raise ValueError("post fields missing or unknown")
    if any(not isinstance(post[field], str) for field in POST_FIELDS - {"asset_sha256"}):
        raise ValueError("post text fields must be strings")
    if any(not post[field].strip() for field in ("post_id", "version", "strategy_revision")):
        raise ValueError("post ID, version and strategy revision are required")
    hashes = post["asset_sha256"]
    if not isinstance(hashes, list) or any(
        not isinstance(item, str) or not re.fullmatch(r"[a-f0-9]{64}", item)
        for item in hashes
    ):
        raise ValueError("expected an ordered list of SHA-256 asset digests")
    if not hashes and not post["caption"].strip():
        raise ValueError("caption or media is required")
    if post["destination"] and not post["cta"].strip():
        raise ValueError("destination requires an explicit CTA")

    platform, account = post["platform"], post["account_id"]
    if platform not in PLATFORMS or not is_id(account):
        raise ValueError("invalid platform or connector account ID")
    if not isinstance(allowlist, dict) or not isinstance(allowlist.get("accounts"), list):
        raise ValueError("missing allowlist accounts")
    entries = allowlist["accounts"]
    if any(
        not isinstance(item, dict)
        or not isinstance(item.get("platform"), str)
        or not isinstance(item.get("account_id"), str)
        or type(item.get("enabled")) is not bool
        for item in entries
    ):
        raise ValueError("malformed allowlist entry")
    pairs = [(item["platform"], item["account_id"]) for item in entries]
    if len(set(pairs)) != len(pairs):
        raise ValueError("duplicate destination in allowlist")
    if not any(
        pair == (platform, account) and item["enabled"]
        for pair, item in zip(pairs, entries)
    ):
        raise ValueError("destination is not explicitly enabled")

    now = datetime.now(timezone.utc)
    slot = aware_time(post["scheduled_at"])
    if slot <= now:
        raise ValueError("approved slot is no longer in the future")
    digest = exact_digest(post)
    if (
        not isinstance(approval, dict)
        or approval.get("decision") != "approve"
        or not isinstance(approval.get("approver"), str)
        or not approval["approver"].strip()
        or approval.get("post_sha256") != digest
    ):
        raise ValueError("exact post approval not present")
    if aware_time(approval.get("approved_at")) > now:
        raise ValueError("approval timestamp is in the future")
    return adapter.preview(post, digest)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--post", required=True)
    parser.add_argument("--allowlist")
    parser.add_argument("--approval")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--fingerprint", action="store_true", help="Hash only; not approval.")
    action.add_argument("--live", action="store_true", help="Always rejected by the stub.")
    args = parser.parse_args()
    if args.live:
        parser.error("live publishing is not implemented")
    try:
        post = load(args.post)
        if args.fingerprint:
            print(exact_digest(post))
            return
        if not args.allowlist or not args.approval:
            parser.error("dry-run requires --allowlist and --approval")
        result = checked_preview(BlotatoStub(), post, load(args.approval), load(args.allowlist))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Rejected: {error.__class__.__name__}: {error}\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
