# 아내 번역 Second Brain 🧠

일본어→한국어 문학 번역에서 **아내의 번역 스타일**을 학습한 보조 두뇌.
DeepL 직역본과 아내의 수정본을 문장 단위로 대조·분석해, 그녀가 어떤 어휘·문체·
표기를 선택하는지 규칙과 사례로 추출했습니다. Claude.ai에 올려 번역할 때 쓰세요.

## 📁 구성

```
secondbrain/
├─ brain/                    ← ★ 실제 두뇌 (Claude.ai에 올릴 것)
│  ├─ custom_instructions.md  프로젝트 지침(복붙용)
│  ├─ style_guide.md          문체 규칙 (사람이 읽고 고칠 수 있음)
│  ├─ glossary.yaml           고유명사·어휘·단위 표기
│  ├─ anti_patterns.yaml      DeepL 직역 함정
│  ├─ exemplars.jsonl         실제 수정 사례 669건 (검색용)
│  └─ open_questions.md       아내가 확인해줄 것들
├─ data/                     ← 분석 중간 산출물
│  ├─ alignment.jsonl / alignment_review.md   3자 정렬 결과
│  ├─ edits.jsonl / sub_freq.tsv              수정 추출/집계
└─ scripts/                  ← 분석 파이프라인 (번역 더 쌓이면 재실행)
   ├─ extract_align.py   1) 일본어‖DeepL‖아내 문장 정렬
   ├─ extract_edits.py   2) 수정 단위 추출/집계
   ├─ generate_brain.py  3) 사례집·용어후보 생성
   └─ merge_delta.py     세션 delta.jsonl을 브레인 파일에 병합(문장 단위 성장)
```

## 🚀 아내가 쓰는 법 — 두 가지 경로

### ⭐ 경로 A: 데스크톱 Cowork (자동 학습, 추천 — Max 플랜)
Claude 데스크톱 앱에서 이 폴더를 연결하면 **문장마다 브레인이 파일에 자동 저장**됩니다.
→ 세팅 방법: **`SETUP_데스크톱_맥북.md`** 참고. 지침은 `brain/custom_instructions_cowork.md`.

### 경로 B: claude.ai 웹 Projects (수동 머지)
파일 자동 저장은 안 되지만 어디서나 됨. 아래 단계 + delta 머지(🧠 섹션) 사용.

---

### 경로 B 상세 (Claude.ai 웹, API 키 불필요)

1. [claude.ai](https://claude.ai) 로그인 → **프로젝트(Projects) 새로 만들기**.
2. 프로젝트 **지침(Instructions)** 칸에 `brain/custom_instructions.md` 내용을 붙여넣기.
3. 프로젝트 **지식(Knowledge)** 에 업로드:
   `style_guide.md`, `glossary.yaml`, `anti_patterns.yaml`, `exemplars.jsonl`
4. 이제 그 프로젝트 안에서 일본어 문장을 한 줄씩 붙여넣고 번역받으세요.
   Claude가 아내 스타일 규칙과 과거 사례를 참고해 제안 + 근거를 줍니다.

## 🧠 브레인 키우기 — 문장마다 (주 방식)

Claude.ai는 지식 파일을 스스로 못 고치지만, **대화 중 살아있는 "브레인 추가분"
(delta.jsonl Artifact)을 문장마다 갱신**하도록 지침에 넣어놨습니다.

1. 아내가 DeepL 한글 문장을 다듬을 때, 당신(Claude) 제안과 **다르게 결정**하면
   Claude가 그 학습을 `delta.jsonl`에 한 줄 기록 → **즉시 다음 문장부터 반영**.
   (세션이 진행될수록 똑똑해짐 = 진짜 문장 단위 성장)
2. 작업이 끝나면 아내가 **`delta.jsonl` Artifact를 내려받아** 남편에게 전달.
3. 남편이 영구 저장:
   ```bash
   python3 scripts/merge_delta.py delta.jsonl
   ```
   → `glossary.yaml`·`exemplars.jsonl`에 추가, 새 규칙은 `learned_rules.md`에 누적.
4. 갱신된 `brain/` 파일을 Claude.ai 지식에 **다시 업로드** → 다음 세션부터 영구 반영.

> 즉 "세션 안에서는 자동 성장, 세션 간에는 머지 1번으로 영구화" 구조입니다.

## 🔁 브레인 키우기 — 챕터 단위 (배치, 대량)

아내가 한 챕터를 통째로 다듬어 새 `.docx`가 생기면:

1. 새 DeepL 번역본 + 아내 수정본 `.docx`를 준비.
2. `scripts/extract_align.py` 입력 경로를 새 파일로 바꿔 실행.
3. `extract_edits.py` → `generate_brain.py` 순서로 실행 → 사례 대량 증식.
4. 늘어난 `exemplars.jsonl`·`glossary`를 Claude.ai 지식에 재업로드.
5. `style_guide.md`·`learned_rules.md`·`open_questions.md`는 아내/남편이 직접
   읽고 손으로 다듬어도 됨 (이 두뇌의 주인은 아내입니다).

## ⚠️ 주의 (저작권/사생활)
`data/`와 `brain/exemplars.jsonl`에는 출판 도서(『천사일기』)의 번역 텍스트가
들어 있습니다. **공개 저장소(public)에 올리지 말고 반드시 비공개(private)로** 두세요.

## 🛠 분석 환경
- Python 3.9+ / `pip install python-docx pyyaml`
- 입력 원본 docx는 `~/Documents/번역/`에 있다고 가정 (저장소엔 미포함).
