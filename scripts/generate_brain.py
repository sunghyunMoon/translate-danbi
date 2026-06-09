"""
P3 — 분석 결과를 브레인 데이터로 합성.

입력: data/edits.jsonl
출력:
  - brain/exemplars.jsonl : 수정 사례마다 자동 분류 태그 부착 (P4 검색용 핵심 자산)
  - brain/glossary_auto.tsv: 자동 추출 용어/인명 후보 (사람이 검수해 glossary.yaml로 승격)

태그 체계 (한 사례에 복수 가능):
  name_fix     일본어 인명/지명 표기 교정 (카→가, 키→기, 고야→다카노 등)
  tense_past   현재형 직역체 → 과거형 서사체
  formal_quote 인용문을 존댓말(습니다)로
  particle_ui  の 남발(~의) 제거
  lex_gwanhae  대해/대한 → 관해/관한
  lexical      기타 어휘 교체(짧은 구)
  de_literal   직역투 자연화(어순/표현)
  rewrite      통문장 대폭 재작성 (유사도<0.5)
  punct_quote  부호 통일(따옴표 등)
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BRAIN = ROOT / "brain"


def end_present(s):
    return bool(re.search(r'(?:[는ㄴ]다|이다|한다|된다|있다|없다)[.!?"」』]*$', s.strip()))


def end_past(s):
    return bool(re.search(r'(?:았다|었다|였다|졌다|왔다|갔다)[.!?"」』]*$', s.strip()))


HANGUL_ONLY = re.compile(r'^[가-힣]+$')


def tag_edit(e):
    tags = set()
    deepl, wife = e["deepl"], e["wife"]
    if e["ratio"] < 0.5:
        tags.add("rewrite")
    if end_present(deepl) and end_past(wife):
        tags.add("tense_past")
    if re.search(r'(습니다|입니다|니까)[.?!]*$', wife.strip()) and not re.search(r'습니다|입니다', deepl):
        tags.add("formal_quote")
    for op in e["ops"]:
        if op["tag"] != "replace":
            continue
        d, w = op["deepl"], op["wife"]
        if d.endswith("의") and w == d[:-1]:
            tags.add("particle_ui")
        if ("대해" in d or "대한" in d) and "관" in w:
            tags.add("lex_gwanhae")
        # 인명 표기 교정: 짧고 한글뿐, 첫 글자만 다름
        if (len(d) <= 6 and len(w) <= 6 and HANGUL_ONLY.match(d.rstrip("은는이가을를의도"))
                and len(d) >= 2 and len(w) >= 2 and d[1:] == w[1:] and d[0] != w[0]):
            tags.add("name_fix")
        if re.search(r'["“”]', d) != re.search(r'["“”]', w) or "「" in d or "「" in w:
            tags.add("punct_quote")
        if "rewrite" not in tags and len(d) <= 12 and len(w) <= 12:
            tags.add("lexical")
    if not tags:
        tags.add("de_literal")
    return sorted(tags)


def main():
    BRAIN.mkdir(exist_ok=True)
    edits = [json.loads(l) for l in open(DATA / "edits.jsonl")]

    tag_count = Counter()
    with open(BRAIN / "exemplars.jsonl", "w", encoding="utf-8") as f:
        for e in edits:
            tags = tag_edit(e)
            tag_count.update(tags)
            rec = {
                "ja": e["ja"][:200], "deepl": e["deepl"], "wife": e["wife"],
                "ratio": e["ratio"], "page": e["page"], "tags": tags,
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # 용어/인명 자동 후보 (name_fix + 짧은 반복 치환)
    sub = Counter()
    ex = {}
    for e in edits:
        for op in e["ops"]:
            if op["tag"] == "replace" and 1 <= len(op["deepl"]) <= 14 and 1 <= len(op["wife"]) <= 14:
                k = (op["deepl"], op["wife"])
                sub[k] += 1
                ex.setdefault(k, e["ja"][:40])
    with open(BRAIN / "glossary_auto.tsv", "w", encoding="utf-8") as f:
        f.write("count\tdeepl\twife\tja_example\n")
        for (d, w), n in sub.most_common():
            if n >= 2 or re.search(r'[一-龥ぁ-んァ-ヶ]', ex[(d, w)]):
                f.write(f"{n}\t{d}\t{w}\t{ex[(d,w)]}\n")

    print(f"사례집: {len(edits)}건 → brain/exemplars.jsonl")
    print(f"태그 분포: {dict(tag_count.most_common())}")
    print(f"용어/인명 후보: brain/glossary_auto.tsv")


if __name__ == "__main__":
    main()
