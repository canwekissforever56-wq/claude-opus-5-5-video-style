"""Validate measured frame traces and review evidence. Python 3.9+."""
import hashlib
import json
import math
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(paths):
    h = hashlib.sha256()
    for path in sorted(paths):
        require(path.is_file() and path.stat().st_size, f"missing or empty: {path}")
        h.update(path.name.encode())
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1048576), b""):
                h.update(chunk)
    return h.hexdigest()


def frames(root, *, legacy=False):
    files = [root / "keyframes" / f"{i:02}.png" for i in range(1, 5)]
    for p in files:
        with p.open("rb") as f:
            header = f.read(24)
        require(header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR"
                and min(int.from_bytes(header[i:i+4], "big") for i in (16, 20)) >= 720,
                f"invalid or low resolution PNG: {p}")
    require(len({hashlib.sha256(p.read_bytes()).digest() for p in files}) == 4,
            "four distinct renders required")
    page = root / "keyframes" / "index.html"
    if not legacy:
        require(page.is_file() and page.stat().st_size, "empty keyframes/index.html")
        files.append(page)
        files.extend(p for p in page.parent.rglob("*") if p.is_file()
                     and p.suffix.lower() in (".js", ".css", ".mjs"))
    return digest(files)


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def note(x):
    return isinstance(x, str) and bool(x.strip())


def audit(root, stage):
    folder = root / stage
    require((folder / "index.html").is_file(), f"missing {stage}/index.html")
    qa = root / "qa" / stage
    review = qa / "review.json"
    trace = qa / "frames.jsonl"
    report = json.loads(review.read_text(encoding="utf-8"))
    expected = digest(p for p in folder.rglob("*") if p.is_file())
    require(report["build"] == expected, "build changed: repeat QA")
    require(report["trace"] == digest([trace]), "trace changed: repeat review")
    fps, seconds = report["fps"], report["seconds"]
    require(number(fps) and fps > 0 and number(seconds) and seconds > 0, "invalid timeline")
    total = math.ceil(seconds * fps - 1e-8)
    require(total > 0, "empty timeline")
    reviewed = report["reviewed"]
    require(isinstance(reviewed, list) and all(type(i) is int and 0 <= i < total for i in reviewed)
            and {0, total-1, *(int(i*fps/2) for i in range(math.ceil(seconds*2)))} <= set(reviewed),
            "missing first, last or half-second visual review")
    for key in ("visual", "motion", "player", "audio", "seams"):
        require(note(report[key]), "missing review: " + key)
    require(report["unresolved"] == [], "unresolved issues")
    require(isinstance(report["beats"], list), "missing beats")
    for target, actual in report["beats"]:
        require(all(number(v) and 0 <= v < total for v in (target, actual))
                and abs(target-actual) <= 2, "sync error >2 frames")
    changes = []
    with trace.open(encoding="utf-8") as stream:
        for i, line in enumerate(stream):
            row = json.loads(line)
            require(type(row["frame"]) is int and row["frame"] == i and i < total, f"frame gap at {i}")
            for k in ("overflow", "overlap", "occlusion", "crossings", "fonts", "jumps", "flash"):
                require(type(row[k]) is int and row[k] == 0, f"frame {i}: {k}")
            require(isinstance(row["ports"], list), "missing port list")
            for x, y, tx, ty in row["ports"]:
                require(all(number(v) for v in (x,y,tx,ty)) and math.hypot(x-tx, y-ty) <= 1,
                        f"frame {i}: port error >1 px")
            d = row["delta"]
            require(number(d) and 0 <= d <= 1 and (i or d == 0), f"frame {i}: invalid delta")
            changes.append(d)
    require(len(changes) == total, f"expected {total} frames, got {len(changes)}")
    require(total == 1 or any(changes), "no motion detected")
    pending = []
    for i, d in enumerate(changes):
        nearby = changes[max(1,i-3):i] + changes[i+1:i+4]
        if d > max(.015, 4 * sorted(nearby)[len(nearby)//2] if nearby else 0):
            if not note(report["spikes"].get(str(i))):
                pending.append(i)
    require(not pending, f"review frame difference spikes {pending}")
    return expected + digest([review, trace])


if __name__ == "__main__":
    import sys
    root, stage = Path(sys.argv[1]), sys.argv[2]
    require(stage in ("sample", "final"), "expected sample or final")
    print(json.dumps(dict(build=digest(p for p in (root/stage).rglob("*") if p.is_file()),
                          trace=digest([root/"qa"/stage/"frames.jsonl"]))))
