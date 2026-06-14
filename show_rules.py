import json, os

rules_dir = "data/cbc_rules"
for f in sorted(os.listdir(rules_dir)):
    path = os.path.join(rules_dir, f)
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    meta = data["meta"]
    print(f"\n{'='*70}")
    print(f"{meta['title']} ({f})")
    print(f"Ref: {meta['ref']}  |  Version: {meta['version']}  |  Applies To: {meta['applies_to']}")
    print(f"{'='*70}")
    total = 0
    for cat_key, cat in data["categories"].items():
        checks = cat.get("checks", [])
        total += len(checks)
        print(f"\n  [{cat_key}] {cat['title']}  ({len(checks)} checks)")
        for c in checks:
            sev = c.get("severity", "?")
            print(f"    {c['id']:14s} {c['name']:40s} [{sev}]")
    print(f"\n  >>> TOTAL: {total} checks")
