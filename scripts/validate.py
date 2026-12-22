"""Check briefs.json before it is published. Standard library only."""
import json
import re
import sys

TOPICS = {"business", "deepseek", "other"}
TYPES = {"law", "guidance", "enforcement", "ban", "court", "policy", "news"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
errors = []


def err(msg):
    errors.append(msg)


def https(value):
    return isinstance(value, str) and value.startswith("https://")


try:
    with open("briefs.json", encoding="utf-8") as fh:
        data = json.load(fh)
except Exception as exc:  # noqa: BLE001
    print(f"briefs.json does not parse: {exc}")
    sys.exit(1)

briefs = data.get("briefs") if isinstance(data, dict) else None
if not isinstance(briefs, list) or not briefs:
    print('briefs.json must be an object with a non-empty "briefs" list')
    sys.exit(1)

if not (isinstance(briefs[-1], dict) and briefs[-1].get("placeholder") is True):
    err("the placeholder entry must stay as the last element")

seen = set()
previous = None
for i, b in enumerate(briefs[:-1]):
    where = f"brief {i}"
    if not isinstance(b, dict):
        err(f"{where}: not an object")
        continue
    d = b.get("date")
    if not (isinstance(d, str) and DATE.match(d)):
        err(f"{where}: bad date {d!r}")
        continue
    where = f"brief {d}"
    if d in seen:
        err(f"{where}: date appears more than once")
    seen.add(d)
    if previous is not None and d > previous:
        err(f"{where}: briefs must be newest first")
    previous = d
    if not (isinstance(b.get("topLine"), str) and b["topLine"].strip()):
        err(f"{where}: topLine is missing")
    # Briefs written after the review pass was introduced must record it.
    if d >= "2026-12-23" and "Review pass:" not in str(b.get("note", "")):
        err(f'{where}: note must end with the "Review pass: ..." sentence from Step 3b')
    points = b.get("summary")
    if d >= "2026-12-23" or points is not None:
        if not (isinstance(points, list) and 3 <= len(points) <= 5
                and all(isinstance(p, str) and p.strip() for p in points)):
            err(f"{where}: summary must be a list of 3 to 5 sentences")
    items = b.get("items")
    if not isinstance(items, list):
        err(f"{where}: items must be a list")
        items = []
    counts = {}
    for j, it in enumerate(items):
        w = f"{where} item {j}"
        if not isinstance(it, dict):
            err(f"{w}: not an object")
            continue
        if it.get("topic") not in TOPICS:
            err(f"{w}: unknown topic {it.get('topic')!r}")
        counts[it.get("topic")] = counts.get(it.get("topic"), 0) + 1
        if it.get("type") not in TYPES:
            err(f"{w}: unknown type {it.get('type')!r}")
        for field in ("headline", "summary", "jurisdiction"):
            if not (isinstance(it.get(field), str) and it[field].strip()):
                err(f"{w}: {field} is missing")
        links = [it.get(k) for k in ("officialUrl", "coverageUrl") if it.get(k)]
        if not links:
            err(f"{w}: needs an officialUrl or a coverageUrl")
        for link in links:
            if not https(link):
                err(f"{w}: link must start with https://")
        if it.get("date") and not DATE.match(str(it["date"])):
            err(f"{w}: bad item date")
        for value in it.values():
            if isinstance(value, str) and re.search(r"<[a-zA-Z/!]", value):
                err(f"{w}: fields must be plain text, no HTML")
    for topic, limit in (("business", 6), ("deepseek", 4), ("other", 4)):
        if counts.get(topic, 0) > limit:
            err(f"{where}: more than {limit} {topic} items")
    watch = b.get("watch", [])
    if not isinstance(watch, list):
        err(f"{where}: watch must be a list")
        watch = []
    for j, wt in enumerate(watch):
        if not isinstance(wt, dict) or not wt.get("text"):
            err(f"{where} watch {j}: text is missing")
        elif wt.get("url") and not https(wt["url"]):
            err(f"{where} watch {j}: link must start with https://")

if errors:
    print("briefs.json failed the check:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"briefs.json OK: {len(briefs) - 1} brief(s)")
