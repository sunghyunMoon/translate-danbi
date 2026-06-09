"""
P2-a — 정렬된 쌍에서 '무엇이 바뀌었는지'를 기계적으로 추출/집계.

입력: data/alignment.jsonl (op=pair, changed=True 인 것)
출력:
  - data/edits.jsonl    : 수정 쌍마다 단어단위 치환 목록 + 일본어 문맥
  - data/sub_freq.tsv   : (DeepL구 → 아내구) 빈도 집계 (반복 = 고신뢰 용어집 후보)

단어 치환 추출은 공백 토큰 기준 difflib opcodes로 'replace' 구간만 뽑는다.
(한국어 형태소 분석기 없이도 구 단위 치환은 충분히 잡힘: 예 '죽은 날'→'세상을 떠난 날')
"""
import json
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def tokens(s):
    return s.split()


def diff_ops(deepl, wife):
    """공백 토큰 기준 치환/삽입/삭제 구간 추출."""
    a, b = tokens(deepl), tokens(wife)
    sm = SequenceMatcher(None, a, b)
    ops = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        src = " ".join(a[i1:i2])
        dst = " ".join(b[j1:j2])
        ops.append({"tag": tag, "deepl": src, "wife": dst})
    return ops


def main():
    rows = [json.loads(l) for l in open(DATA / "alignment.jsonl")]
    changed = [r for r in rows if r.get("op") == "pair" and r.get("changed")]
    print(f"수정 발생 쌍: {len(changed)}")

    edits = []
    sub_counter = Counter()          # (deepl_phrase, wife_phrase) -> n
    sub_example = {}                  # 대표 일본어 예시
    for r in changed:
        ops = diff_ops(r["deepl"], r["wife"])
        edits.append({
            "page": r["page"], "ratio": r["ratio"],
            "ja": r["ja_para"], "deepl": r["deepl"], "wife": r["wife"],
            "ops": ops,
        })
        for op in ops:
            if op["tag"] == "replace" and op["deepl"] and op["wife"]:
                # 너무 긴 구(통문장 재작성)는 용어집에서 제외, 사례집으로만
                if len(op["deepl"]) <= 18 and len(op["wife"]) <= 18:
                    key = (op["deepl"], op["wife"])
                    sub_counter[key] += 1
                    sub_example.setdefault(key, r["ja_para"][:50])

    with open(DATA / "edits.jsonl", "w", encoding="utf-8") as f:
        for e in edits:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    with open(DATA / "sub_freq.tsv", "w", encoding="utf-8") as f:
        f.write("count\tdeepl\twife\tja_example\n")
        for (d, w), n in sub_counter.most_common():
            f.write(f"{n}\t{d}\t{w}\t{sub_example[(d,w)]}\n")

    rep = sum(1 for _, n in sub_counter.items() if n >= 2)
    print(f"치환 구 종류: {len(sub_counter)} | 반복(>=2회): {rep}")
    print(f"저장: data/edits.jsonl, data/sub_freq.tsv")
    print("\n=== 반복 치환 상위 25 (용어집 1순위 후보) ===")
    for (d, w), n in sub_counter.most_common(25):
        print(f"  {n}회  {d!r} → {w!r}")


if __name__ == "__main__":
    main()
