"""
P1 — 3자(일본어 / DeepL / 아내수정) 문장 정렬 + diff 추출.

입력:
  - 일한대조본.docx : 표 형태로 (일본어 문단 ‖ DeepL 문단) 쌍이 페이지별로 정렬돼 있음
  - 아내수정본.docx : 페이지 앵커 없는 깔끔한 읽기본(아내 최종 문장)

방식:
  1) 대조본에서 (part, page, 일본어문단, DeepL문단) 레코드 추출 → DeepL을 문장 단위로 쪼갬
  2) 아내 문장도 추출
  3) 아내문장↔DeepL문장을 앵커 기반 밴드 정렬(순서보존 + 단조 제약)
  4) 결과를 alignment.jsonl(기계용) + alignment_review.md(사람 검수용)로 출력

출력:
  - data/alignment.jsonl
  - data/alignment_review.md
"""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

SRC = Path.home() / "Documents" / "번역"
DAEJO = SRC / "천사일기_전체_일한대조본.docx"
WIFE = SRC / "천사일기_천사일기_260606.docx"
OUT = Path(__file__).resolve().parent.parent / "data"

from docx import Document
from docx.document import Document as _Doc
from docx.table import Table
from docx.text.paragraph import Paragraph


def iter_block_items(parent):
    """문서를 본문 순서대로 (문단 | 표) 순회."""
    if isinstance(parent, _Doc):
        body = parent.element.body
    else:
        body = parent._element
    for child in body.iterchildren():
        if child.tag.endswith("}p"):
            yield Paragraph(child, parent)
        elif child.tag.endswith("}tbl"):
            yield Table(child, parent)


SENT_END = re.compile(r'(?<=[.!?…。」』”"\'])[\s　]+')


def split_sents(text):
    text = text.strip()
    if not text:
        return []
    return [s.strip() for s in SENT_END.split(text) if s.strip()]


def norm(s):
    return re.sub(r'\s+', '', re.sub(r'[^\w가-힣ぁ-んァ-ヶ一-龥]', '', s))


def ratio(a, b):
    return SequenceMatcher(None, a, b).ratio()


def load_deepl_with_ja():
    """대조본에서 DeepL 문장 시퀀스를 만들되 각 문장에 일본어 문단을 매단다."""
    doc = Document(str(DAEJO))
    part, page = "?", "?"
    deepl_sents = []  # dict: part,page,ja_para,deepl_para,deepl_sent
    for block in iter_block_items(doc):
        if isinstance(block, Paragraph):
            sn = block.style.name
            if sn == "Heading 1":
                part = block.text.strip()
            elif sn == "Heading 2":
                page = block.text.strip()
            continue
        # Table: 한 페이지. 첫 행은 헤더.
        for ri, row in enumerate(block.rows):
            cells = row.cells
            if len(cells) < 2:
                continue
            ja = cells[0].text.strip()
            ko = cells[1].text.strip()
            if ja == "일본어 원문" or ko.startswith("한국어 ("):
                continue
            for ds in split_sents(ko):
                deepl_sents.append({
                    "part": part, "page": page,
                    "ja_para": ja, "deepl_para": ko, "deepl_sent": ds,
                })
    return deepl_sents


def load_wife_sents():
    doc = Document(str(WIFE))
    sents = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        for s in split_sents(t):
            sents.append(s)
    return sents


def calibrate(wife_sents, dn):
    """고신뢰 앵커로 선형모델(di ≈ a*wi + b) 적합."""
    anchors = []
    step = max(1, len(wife_sents) // 25)
    for wi in range(0, len(wife_sents), step):
        wn = norm(wife_sents[wi])
        if len(wn) < 8:
            continue
        bi, br = -1, 0.0
        for j in range(len(dn)):
            if not dn[j] or abs(len(dn[j]) - len(wn)) > max(len(wn), len(dn[j])) * 0.5:
                continue
            r = ratio(wn, dn[j])
            if r > br:
                br, bi = r, j
        if br >= 0.7:
            anchors.append((wi, bi))
    if len(anchors) < 2:
        # fallback: identity-ish
        return 1.0, 0.0, anchors
    n = len(anchors)
    sx = sum(a[0] for a in anchors)
    sy = sum(a[1] for a in anchors)
    sxx = sum(a[0] ** 2 for a in anchors)
    sxy = sum(a[0] * a[1] for a in anchors)
    denom = n * sxx - sx * sx
    a = (n * sxy - sx * sy) / denom if denom else 1.0
    b = (sy - a * sx) / n
    return a, b, anchors


NOTE_PAT = re.compile(r'옮긴이|(\(|（).{0,40}(『|「).+(』|」)|^\(.+\)$|장\s*\d+[~～]?\d*절')


def is_addition_like(s):
    """옮긴이 주·성경구절·인용 출처처럼 아내가 새로 넣었을 법한 문장인가."""
    return bool(NOTE_PAT.search(s.strip()))


def nw_align(wife_sents, deepl_sents, a, b, W=45, GAP=-0.25):
    """밴드 제한 Needleman-Wunsch 전역 정렬.
    - 대각(diag)=쌍 매칭, 위(up)=아내 추가, 왼쪽(left)=DeepL 누락(병합/생략)
    - 위치로 묶이면 유사도가 낮아도(=많이 고친 문장) 쌍으로 잡힘
    반환: [{wi, di, ratio, op}] op ∈ pair|wife_add|deepl_del
    """
    wn = [norm(w) for w in wife_sents]
    dn = [norm(d["deepl_sent"]) for d in deepl_sents]
    N, M = len(wife_sents), len(deepl_sents)

    def center(i):
        return a * i + b

    def sim(i, j):
        if not wn[i] or not dn[j]:
            return 0.0
        if abs(len(wn[i]) - len(dn[j])) > max(len(wn[i]), len(dn[j])) * 0.92:
            return 0.0
        return ratio(wn[i], dn[j])

    NEG = -1e9
    # 밴드: 각 i에서 j ∈ [center(i)-W, center(i)+W]
    def jband(i):
        c = int(center(i))
        return max(0, c - W), min(M, c + W + 1)

    # DP 점수 + 역추적. 밴드 밖은 NEG.
    score = [[NEG] * (M + 1) for _ in range(N + 1)]
    back = [[None] * (M + 1) for _ in range(N + 1)]
    score[0][0] = 0.0
    for j in range(1, M + 1):
        score[0][j] = score[0][j - 1] + GAP
        back[0][j] = "L"
    for i in range(1, N + 1):
        score[i][0] = score[i - 1][0] + GAP
        back[i][0] = "U"
        lo, hi = jband(i - 1)
        for j in range(1, M + 1):
            up = score[i - 1][j] + GAP
            best, op = up, "U"
            left = score[i][j - 1] + GAP
            if left > best:
                best, op = left, "L"
            if lo < j <= hi:
                d = score[i - 1][j - 1] + sim(i - 1, j - 1)
                if d >= best:
                    best, op = d, "D"
            score[i][j] = best
            back[i][j] = op

    # 역추적
    i, j = N, M
    out = []
    while i > 0 or j > 0:
        op = back[i][j]
        if op == "D":
            r = sim(i - 1, j - 1)
            out.append({"wi": i - 1, "di": j - 1, "ratio": round(r, 3),
                        "op": "pair"})
            i, j = i - 1, j - 1
        elif op == "U":
            out.append({"wi": i - 1, "di": None, "ratio": 0.0,
                        "op": "wife_add"})
            i -= 1
        else:
            out.append({"di": j - 1, "wi": None, "op": "deepl_del"})
            j -= 1
    out.reverse()

    # 후처리: 쓰레기 쌍 분리
    #  - 유사도 0.2 미만: 위치만으로 강제 매칭된 오정렬 → 분리
    #  - 0.2~0.28 + 추가성(옮긴이주/인용): 아내 신규문장 → 분리
    cleaned = []
    for r in out:
        if r["op"] == "pair":
            bad = r["ratio"] < 0.2
            note = r["ratio"] < 0.28 and is_addition_like(wife_sents[r["wi"]])
            if bad or note:
                cleaned.append({"wi": r["wi"], "di": None, "ratio": 0.0,
                                "op": "wife_add"})
                cleaned.append({"di": r["di"], "wi": None, "op": "deepl_del"})
                continue
        cleaned.append(r)
    return cleaned


def _best_in_window(wn_i, dn, deepl_sents, lo, hi):
    """[lo,hi) 구간에서 단일 문장 최적 매칭. (idx, ratio) 반환."""
    bi, br = -1, 0.0
    for j in range(lo, hi):
        if not dn[j]:
            continue
        if abs(len(dn[j]) - len(wn_i)) > max(len(wn_i), len(dn[j])) * 0.9:
            continue
        r = ratio(wn_i, dn[j])
        if r > br:
            br, bi = r, j
    return bi, br


def band_align(wife_sents, deepl_sents, a, b, back=8, fwd=42, thresh=0.45):
    """적응형 커서 정렬.
    - 커서(직전 매칭 위치)를 중심으로 [커서-back, 커서+fwd] 탐색
    - 다대일(아내가 쪼갬) 허용: 매칭돼도 커서를 bi+1이 아니라 bi로 둠
    - 매칭 실패 시 선형모델로 커서 재시드(드리프트 복구)
    - 병합(아내가 합침) 시도: 인접 DeepL 2문장 연결과도 비교
    """
    dn = [norm(d["deepl_sent"]) for d in deepl_sents]
    wn = [norm(w) for w in wife_sents]
    records = []
    cursor = int(b)  # wi=0 예측
    for wi in range(len(wife_sents)):
        if len(wn[wi]) < 3:
            records.append({"wi": wi, "di": None, "ratio": 0.0})
            continue
        lo = max(0, cursor - back)
        hi = min(len(deepl_sents), cursor + fwd)
        bi, br = _best_in_window(wn[wi], dn, deepl_sents, lo, hi)

        # 병합 가능성: 아내 문장이 길면 인접 DeepL 2개 연결과 비교
        merge_di = None
        if len(wn[wi]) > 25:
            for j in range(lo, min(hi, len(deepl_sents) - 1)):
                if not dn[j] or not dn[j + 1]:
                    continue
                cat = dn[j] + dn[j + 1]
                r = ratio(wn[wi], cat)
                if r > br + 0.05:
                    br, bi, merge_di = r, j, j + 1

        if bi >= 0 and br >= thresh:
            rec = {"wi": wi, "di": bi, "ratio": round(br, 3)}
            if merge_di is not None:
                rec["merge_di"] = merge_di
            records.append(rec)
            cursor = bi  # 다대일 허용(동일 di 재매칭 가능)
        else:
            cursor = int(a * wi + b)  # 선형 재시드
            records.append({"wi": wi, "di": None, "ratio": round(br, 3),
                            "predict": cursor})
    return records


def main():
    OUT.mkdir(exist_ok=True)
    print("[1/4] 대조본에서 일본어‖DeepL 추출...")
    deepl_sents = load_deepl_with_ja()
    print(f"      DeepL 문장 {len(deepl_sents)}개")
    print("[2/4] 아내 수정본 문장 추출...")
    wife_sents = load_wife_sents()
    print(f"      아내 문장 {len(wife_sents)}개")

    print("[3/4] 앵커 보정 + NW 전역 정렬...")
    dn = [norm(d["deepl_sent"]) for d in deepl_sents]
    a, b, anchors = calibrate(wife_sents, dn)
    print(f"      선형모델 di ≈ {a:.3f}·wi + {b:.1f}  (앵커 {len(anchors)}개)")
    aln = nw_align(wife_sents, deepl_sents, a, b)

    # 커버리지 밖(아내가 손 안 댄 파트)의 deepl_del은 제거
    pair_dis = [r["di"] for r in aln if r["op"] == "pair"]
    cov_lo, cov_hi = (min(pair_dis), max(pair_dis)) if pair_dis else (0, 0)
    aln = [r for r in aln
           if r["op"] != "deepl_del" or cov_lo <= r["di"] <= cov_hi]

    pairs = [r for r in aln if r["op"] == "pair"]
    wadd = [r for r in aln if r["op"] == "wife_add"]
    ddel = [r for r in aln if r["op"] == "deepl_del"]
    strong = [r for r in pairs if r["ratio"] >= 0.6]
    changed = [r for r in pairs
               if norm(wife_sents[r["wi"]]) != norm(deepl_sents[r["di"]]["deepl_sent"])]
    n_wife = len(wife_sents)
    print(f"      쌍 매칭 {len(pairs)}/{n_wife} ({100*len(pairs)//n_wife}%) | "
          f"강한 {len(strong)} | 수정발생 {len(changed)}")
    print(f"      아내 추가문장 {len(wadd)} | DeepL 누락(병합/생략) {len(ddel)}")

    # alignment.jsonl — pair / wife_add 만 (브레인 입력용)
    jl = OUT / "alignment.jsonl"
    with open(jl, "w", encoding="utf-8") as f:
        for r in aln:
            if r["op"] == "pair":
                wi, di = r["wi"], r["di"]
                d = deepl_sents[di]
                rec = {"op": "pair", "wi": wi, "di": di, "ratio": r["ratio"],
                       "page": d["page"], "ja_para": d["ja_para"],
                       "deepl": d["deepl_sent"], "wife": wife_sents[wi],
                       "changed": norm(wife_sents[wi]) != norm(d["deepl_sent"])}
            elif r["op"] == "wife_add":
                rec = {"op": "wife_add", "wi": r["wi"],
                       "wife": wife_sents[r["wi"]]}
            else:
                d = deepl_sents[r["di"]]
                rec = {"op": "deepl_del", "di": r["di"], "page": d["page"],
                       "deepl": d["deepl_sent"]}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"[4/4] 저장: {jl}")

    # review.md — 사람 검수용
    md = OUT / "alignment_review.md"
    with open(md, "w", encoding="utf-8") as f:
        f.write("# 정렬 검수본 (P1)\n\n")
        f.write(f"- 아내 문장 {n_wife} / 쌍매칭 {len(pairs)} "
                f"({100*len(pairs)//n_wife}%) / 아내추가 {len(wadd)}\n")
        f.write("- 🔵 = DeepL과 다름(수정 발생) / ⚪ = 거의 동일\n")
        f.write("- ➕ = 아내가 새로 넣은 문장(옮긴이주·인용 등, DeepL에 없음)\n")
        f.write("- ➖ = DeepL엔 있으나 아내가 합치거나 뺀 문장\n\n---\n\n")
        cur_page = None
        for r in aln:
            if r["op"] == "pair":
                d = deepl_sents[r["di"]]
                w = wife_sents[r["wi"]]
                if d["page"] != cur_page:
                    cur_page = d["page"]
                    f.write(f"\n## {cur_page}\n\n")
                mark = "🔵" if norm(w) != norm(d["deepl_sent"]) else "⚪"
                f.write(f"{mark} **[{r['ratio']}]**\n")
                f.write(f"- 🇯🇵 {d['ja_para'][:120]}\n")
                f.write(f"- DeepL: {d['deepl_sent']}\n")
                f.write(f"- 아내 : {w}\n\n")
            elif r["op"] == "wife_add":
                f.write(f"➕ 아내추가: {wife_sents[r['wi']]}\n\n")
            else:
                f.write(f"➖ DeepL누락: {deepl_sents[r['di']]['deepl_sent']}\n\n")
    print(f"      저장: {md}")
    print(f"\n[요약] 검수 파일 확인:\n  {md}")


if __name__ == "__main__":
    main()
