"""Check manually recorded text/head boxes and timing against house guides."""
import argparse
import json
import math
from pathlib import Path


VERTICAL = {
    "instagram": ((96, 260, 864, 1430), (285, 1200)),
    "tiktok": ((96, 260, 840, 1350), (300, 1160)),
    "youtube": ((96, 240, 840, 1400), (300, 1200)),
    "linkedin": ((96, 260, 984, 1520), (320, 1220)),
}
ADAPTED = ((96, 120, 984, 1170), (135, 1010))
FORMATS = {
    "instagram": {"video", "carousel"},
    "tiktok": {"video", "carousel"},
    "youtube": {"video"},
    "linkedin": {"video", "document"},
}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def fits(box, area):
    if not isinstance(box, list) or len(box) != 4 or not all(map(number, box)):
        return False
    x1, y1, x2, y2 = box
    left, top, right, bottom = area
    return left <= x1 < x2 <= right and top <= y1 < y2 <= bottom


def check(spec):
    if not isinstance(spec, dict):
        return ["expected a JSON object"]
    platform, kind = spec.get("platform"), spec.get("format")
    if not isinstance(platform, str) or platform not in VERTICAL:
        return ["unknown platform"]
    if not isinstance(kind, str) or kind not in FORMATS[platform]:
        return ["format is not supported by this house guide"]
    width, height = spec.get("width"), spec.get("height")
    if type(width) is not int or type(height) is not int:
        return ["width and height must be integers"]
    allowed = (
        {(9, 16), (4, 5)} if platform == "linkedin" and kind == "video"
        else {(9, 16), (4, 5)} if platform == "tiktok" and kind == "carousel"
        else {(9, 16)} if kind == "video"
        else {(4, 5)}
    )
    ratio = next(((x, y) for x, y in allowed if width * y == height * x), None)
    if width < 720 or height < 900 or ratio is None:
        return ["canvas must be at least 720×900 and use the house aspect ratio"]
    vertical = ratio == (9, 16)
    base_height = 1920 if vertical else 1350
    text, (crown, chin) = VERTICAL[platform] if vertical else ADAPTED
    sx, sy = width / 1080, height / base_height
    area = tuple(value * scale for value, scale in zip(text, (sx, sy, sx, sy)))
    issues = []
    boxes = spec.get("text_boxes")
    if not isinstance(boxes, list) or not all(fits(box, area) for box in boxes):
        issues.append("each text box must fit within the safe-area rectangle")
    if spec.get("head_present") is True:
        if not fits(spec.get("head_box"), (0, crown * sy, width, chin * sy)):
            issues.append("head box crosses the house crown or chin cutoff")
    elif spec.get("head_present") is not False:
        issues.append("record whether a head is present")
    if kind == "video":
        if spec.get("moving_frame_one") is not True:
            issues.append("confirm movement at frame one")
        hold = spec.get("hook_hold_seconds")
        if not number(hold) or not 5 <= hold <= 6:
            issues.append("hook overlay must hold for 5–6 seconds")
        if not boxes:
            issues.append("record at least the hook text box")
    else:
        if spec.get("outfit_continuity") not in ("confirmed", "not-applicable"):
            issues.append("record one-outfit continuity or not-applicable for the sequence")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args = parser.parse_args()
    try:
        spec = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        parser.exit(1, "FAIL: cannot read JSON manifest\n")
    issues = check(spec)
    if issues:
        parser.exit(1, "FAIL: " + "; ".join(issues) + "\n")
    print("PASS: house-format manifest; native preview still required.")


if __name__ == "__main__":
    main()
