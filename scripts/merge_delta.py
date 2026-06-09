"""
브레인 성장 머지 — Claude.ai 세션에서 받은 delta.jsonl을 실제 브레인 파일에 합침.

사용법:
    python3 scripts/merge_delta.py <내려받은_delta.jsonl>

동작:
    - type=glossary  → brain/glossary.yaml 의 names/terms/units/fixes 에 추가(중복 제외)
    - type=exemplar  → brain/exemplars.jsonl 에 추가(중복 제외)
    - type=rule      → brain/learned_rules.md 에 누적(남편이 검토 후 style_guide로 승격)
중복 판정: (deepl, wife) 쌍 기준.
"""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
BRAIN = ROOT / "brain"
GLOSSARY = BRAIN / "glossary.yaml"
EXEMPLARS = BRAIN / "exemplars.jsonl"
LEARNED = BRAIN / "learned_rules.md"

KIND_TO_SECTION = {"name": "names", "term": "terms", "unit": "units", "fix": "fixes"}


def load_delta(path):
    items = []
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("//") or ln.startswith("#"):
            continue
        # 코드펜스(```) 같은 잡문자 방어
        if ln.startswith("```"):
            continue
        try:
            items.append(json.loads(ln))
        except json.JSONDecodeError:
            print(f"  [건너뜀] JSON 아님: {ln[:50]}")
    return items


def merge_glossary(items):
    data = yaml.safe_load(GLOSSARY.read_text(encoding="utf-8")) or {}
    for sec in KIND_TO_SECTION.values():
        data.setdefault(sec, [])
    existing = {(e.get("deepl"), e.get("wife"))
               for sec in KIND_TO_SECTION.values() for e in (data[sec] or [])}
    added = 0
    for it in items:
        if it.get("type") != "glossary":
            continue
        sec = KIND_TO_SECTION.get(it.get("kind", "term"), "terms")
        key = (it.get("deepl"), it.get("wife"))
        if key in existing or not key[1]:
            continue
        entry = {k: it[k] for k in ("ja", "deepl", "wife", "note") if it.get(k)}
        data[sec].append(entry)
        existing.add(key)
        added += 1
    if added:
        GLOSSARY.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False,
                           default_flow_style=False),
            encoding="utf-8")
    return added


def merge_exemplars(items):
    existing = set()
    if EXEMPLARS.exists():
        for ln in EXEMPLARS.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                existing.add((r.get("deepl"), r.get("wife")))
    added = 0
    with open(EXEMPLARS, "a", encoding="utf-8") as f:
        for it in items:
            if it.get("type") != "exemplar":
                continue
            key = (it.get("deepl"), it.get("wife"))
            if key in existing or not key[1]:
                continue
            rec = {"ja": it.get("ja", ""), "deepl": it.get("deepl", ""),
                   "wife": it.get("wife", ""), "ratio": None, "page": "신규",
                   "tags": it.get("tags", ["learned"]), "note": it.get("note", "")}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            existing.add(key)
            added += 1
    return added


def merge_rules(items):
    rules = [it for it in items if it.get("type") == "rule"]
    if not rules:
        return 0
    head = "" if LEARNED.exists() else "# 세션에서 학습한 규칙 (검토 후 style_guide로 승격)\n\n"
    with open(LEARNED, "a", encoding="utf-8") as f:
        if head:
            f.write(head)
        for it in rules:
            f.write(f"- {it.get('text','').strip()}\n")
            if it.get("example_deepl") or it.get("example_wife"):
                f.write(f"  - 예: `{it.get('example_deepl','')}` → "
                        f"`{it.get('example_wife','')}`\n")
    return len(rules)


def main():
    if len(sys.argv) < 2:
        print("사용법: python3 scripts/merge_delta.py <delta.jsonl>")
        return 1
    items = load_delta(sys.argv[1])
    print(f"읽은 항목: {len(items)}")
    g = merge_glossary(items)
    e = merge_exemplars(items)
    r = merge_rules(items)
    print(f"  용어집 추가: {g}")
    print(f"  사례집 추가: {e}")
    print(f"  학습규칙 추가: {r} (brain/learned_rules.md)")
    print("\n[완료] 갱신된 brain/ 파일들을 Claude.ai 지식에 다시 업로드하세요.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
