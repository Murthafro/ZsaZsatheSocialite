"""Scan release text and filenames for local denylist terms and common leak patterns."""
import argparse
import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile


PATTERNS = {
    "URL": r"(?:https?|ftp)://[^\s]+|\bwww\.[^\s]+",
    "handle or email": r"(?<![\w@])@[A-Za-z0-9_][A-Za-z0-9_.-]*|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b",
    "credential assignment": r"""\b(?:[\w-]*(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|password))\b["']?\s*(?:=|:)\s*["']?[A-Za-z0-9][\w./+=-]{7,}""",
    "credential token": r"(?:-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|\bBearer[ \t]+[a-z0-9._~+/=-]{16,}|\b(?:gh[pousr]_|github_pat_|sk[-_](?:live[_-]|proj[_-])?|xox[baprs]-|AIza|AKIA)[a-z0-9_-]{14,})",
    "numeric account ID": r"""\baccount[_-]id\b["']?\s*(?:=|:)\s*["']?\d+\b""",
    "embedded media": r"\bdata:(?:image|audio|video|application|font)/",
}
PATTERNS = {label: re.compile(pattern, re.IGNORECASE) for label, pattern in PATTERNS.items()}
CLONE_DOCS = {"README.md", "SETUP.md"}
ARCHIVE_PREFIX = "whitelabeled-social-media-agent/"


def audit(entries, terms, public_clone_url=None):
    clone_line = None
    if public_clone_url is not None:
        if not re.fullmatch("https:" + r"//github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+\.git", public_clone_url):
            raise ValueError("expected a public GitHub clone URL")
        clone_line = f"git clone {public_clone_url} social-media-agent"
    deny = re.compile("|".join(re.escape(term) for term in terms), re.IGNORECASE)
    clone_docs = CLONE_DOCS.copy()
    files = 0
    hits = []
    for name, raw in entries:
        files += 1
        name = name.replace("\\", "/")
        if deny.search(name) or any(pattern.search(name) for pattern in PATTERNS.values()):
            hits.append(f"file {files}: sensitive filename")
        if any(part == "private" or part == ".git" for part in name.split("/")):
            hits.append(f"file {files}: private or repository internals")
        if name.startswith("brand/") and name != "brand/README.md":
            hits.append(f"file {files}: private brand guide or dependency")
        if name.split("/")[-1] in {".env", "allowlist.yaml", "denylist.local.txt"}:
            hits.append(f"file {files}: private control file")
        try:
            body = raw.decode("utf-8-sig")
            if "\0" in body:
                raise UnicodeError
        except UnicodeError:
            hits.append(f"file {files}: binary or non-UTF-8 content needs manual review")
            continue
        for line_number, line in enumerate(body.splitlines(), 1):
            if name in clone_docs and line == clone_line:
                clone_docs.remove(name)
                continue
            labels = [label for label, pattern in PATTERNS.items() if pattern.search(line)]
            if deny.search(line):
                labels.append("local denylist")
            if labels:
                hits.append(f"file {files}, line {line_number}: " + ", ".join(labels))
    return files, hits


def directory_entries(path):
    for item in sorted(path.rglob("*")):
        if set(item.relative_to(path).parts) & {".git", "__pycache__"}:
            continue
        if item.is_symlink():
            raise ValueError("symlink in scanned directory")
        if item.is_file():
            yield item.relative_to(path).as_posix(), item.read_bytes()


def zip_entries(archive):
    for member in sorted(archive.infolist(), key=lambda info: info.filename):
        if not member.is_dir():
            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("symlink in scanned archive")
            yield member.filename.removeprefix(ARCHIVE_PREFIX), archive.read(member)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="release directory or zip")
    parser.add_argument("--denylist", type=Path, required=True, help="private terms, one per line")
    parser.add_argument("--public-clone-url", help="exact public URL allowed in the two root install commands")
    args = parser.parse_args()
    try:
        terms = [
            line for raw in args.denylist.read_text(encoding="utf-8-sig").splitlines()
            if (line := raw.strip()) and not line.startswith("#")
        ]
        if not terms or not any(not (term.startswith("[") and term.endswith("]")) for term in terms):
            raise ValueError("populate the private denylist before scanning")
        if args.target.is_dir():
            files, hits = audit(directory_entries(args.target), terms, args.public_clone_url)
        else:
            with ZipFile(args.target) as archive:
                files, hits = audit(zip_entries(archive), terms, args.public_clone_url)
        if not files:
            raise ValueError("no release files found")
    except (OSError, ValueError, RuntimeError, BadZipFile) as error:
        parser.exit(2, f"Audit could not complete: {type(error).__name__}\n")
    if hits:
        print("\n".join(hits))
        parser.exit(1, f"FAIL: {len(hits)} finding(s) in {files} files.\n")
    print(f"PASS: {files} files; zero leak-audit findings.")


if __name__ == "__main__":
    main()
