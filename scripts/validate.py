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

# ---- rules.json: the standing list of current rules and guidelines ----
RULE_TOPICS = {"business": 0, "deepseek": 1, "other": 2}
RULE_GROUPS = {
    "business": {"US federal", "US states", "International"},
    "deepseek": {"DeepSeek"},
    "other": {"AI tools and models"},
}
KINDS = {"law", "regulation", "order", "guidance", "policy"}
ROLES = {"selling", "building", "internal", "background"}
rules = []
try:
    with open("rules.json", encoding="utf-8") as fh:
        rdata = json.load(fh)
except Exception as exc:  # noqa: BLE001
    err(f"rules.json does not parse: {exc}")
    rdata = None

if rdata is not None:
    rules = rdata.get("rules") if isinstance(rdata, dict) else None
    updated = rdata.get("updated") if isinstance(rdata, dict) else None
    if not (isinstance(updated, str) and DATE.match(updated)):
        err("rules.json: updated must be a YYYY-MM-DD date")
        updated = "9999-12-31"
    overview = rdata.get("overview") if isinstance(rdata, dict) else None
    if not (isinstance(overview, list) and 3 <= len(overview) <= 5
            and all(isinstance(s, str) and s.strip() and len(s) <= 320 for s in overview)):
        err("rules.json: overview must be a list of 3 to 5 short sentences")
    elif any(re.search(r"<[a-zA-Z/!]", s) for s in overview):
        err("rules.json: overview must be plain text, no HTML")
    if not isinstance(rules, list):
        err('rules.json must be an object with a "rules" list')
        rules = []
    if not 15 <= len(rules) <= 40:
        err(f"rules.json: expected 15 to 40 rules, found {len(rules)}")
    ids = set()
    last_rank = 0
    for j, r in enumerate(rules):
        if not isinstance(r, dict):
            err(f"rule {j}: not an object")
            continue
        w = f"rule {r.get('id', j)!r}"
        rid = r.get("id")
        if not (isinstance(rid, str) and re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", rid)):
            err(f"{w}: id must be kebab-case")
        elif rid in ids:
            err(f"{w}: id appears more than once")
        ids.add(rid)
        topic = r.get("topic")
        if topic not in RULE_TOPICS:
            err(f"{w}: unknown topic {topic!r}")
        else:
            if r.get("group") not in RULE_GROUPS[topic]:
                err(f"{w}: group {r.get('group')!r} does not fit topic {topic}")
            if RULE_TOPICS[topic] < last_rank:
                err(f"{w}: rules must be ordered business, deepseek, other")
            last_rank = max(last_rank, RULE_TOPICS[topic])
        if r.get("role") not in ROLES:
            err(f"{w}: role must be selling, building, internal or background")
        if r.get("kind") not in KINDS:
            err(f"{w}: unknown kind {r.get('kind')!r}")
        for field in ("title", "jurisdiction", "summary", "impact"):
            if not (isinstance(r.get(field), str) and r[field].strip()):
                err(f"{w}: {field} is missing")
        if isinstance(r.get("title"), str) and len(r["title"]) > 110:
            err(f"{w}: title is too long")
        for field in ("effective", "changed"):
            if r.get(field) is not None and not DATE.match(str(r[field])):
                err(f"{w}: bad {field} date")
        if not (isinstance(r.get("checked"), str) and DATE.match(r["checked"])):
            err(f"{w}: checked must be a YYYY-MM-DD date")
        elif r["checked"] > updated:
            err(f"{w}: checked is later than the list's updated date")
        status = r.get("status")
        if status not in ("in_force", "upcoming"):
            err(f"{w}: status must be in_force or upcoming")
        elif status == "upcoming":
            eff = r.get("effective")
            if not (isinstance(eff, str) and DATE.match(eff)):
                err(f"{w}: an upcoming rule needs an effective date")
            elif eff <= updated:
                err(f"{w}: effective date has passed, so status should be in_force")
        links = [r.get(k) for k in ("officialUrl", "coverageUrl") if r.get(k)]
        if not links:
            err(f"{w}: needs an officialUrl or a coverageUrl")
        for link in links:
            if not https(link):
                err(f"{w}: link must start with https://")
        for value in r.values():
            if isinstance(value, str) and re.search(r"<[a-zA-Z/!]", value):
                err(f"{w}: fields must be plain text, no HTML")
    for topic in RULE_TOPICS:
        if not any(isinstance(r, dict) and r.get("topic") == topic for r in rules):
            err(f"rules.json: no rules for topic {topic}")

if errors:
    print("The data check failed:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"briefs.json OK: {len(briefs) - 1} brief(s); rules.json OK: {len(rules)} rule(s)")
