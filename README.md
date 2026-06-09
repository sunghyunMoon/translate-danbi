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
   └─ generate_brain.py  3) 사례집·용어후보 생성
```

## 🚀 아내가 쓰는 법 (Claude.ai, API 키 불필요)

1. [claude.ai](https://claude.ai) 로그인 → **프로젝트(Projects) 새로 만들기**.
2. 프로젝트 **지침(Instructions)** 칸에 `brain/custom_instructions.md` 내용을 붙여넣기.
3. 프로젝트 **지식(Knowledge)** 에 업로드:
   `style_guide.md`, `glossary.yaml`, `anti_patterns.yaml`, `exemplars.jsonl`
4. 이제 그 프로젝트 안에서 일본어 문장을 한 줄씩 붙여넣고 번역받으세요.
   Claude가 아내 스타일 규칙과 과거 사례를 참고해 제안 + 근거를 줍니다.

## 🔁 브레인 키우기 (배치 업데이트)

아내가 새 챕터를 번역하면 두뇌를 갱신합니다:

1. 새 DeepL 번역본 + 아내 수정본 `.docx`를 준비.
2. `scripts/extract_align.py` 안의 입력 파일 경로를 새 파일로 바꾸고 실행.
3. `extract_edits.py` → `generate_brain.py` 순서로 실행.
4. 늘어난 `exemplars.jsonl`·`glossary` 를 다시 Claude.ai 지식에 업로드.
5. `style_guide.md`·`open_questions.md`는 아내가 직접 읽고 손으로 다듬어도 됨
   (이 두뇌의 주인은 아내입니다).

## ⚠️ 주의 (저작권/사생활)
`data/`와 `brain/exemplars.jsonl`에는 출판 도서(『천사일기』)의 번역 텍스트가
들어 있습니다. **공개 저장소(public)에 올리지 말고 반드시 비공개(private)로** 두세요.

## 🛠 분석 환경
- Python 3.9+ / `pip install python-docx pyyaml`
- 입력 원본 docx는 `~/Documents/번역/`에 있다고 가정 (저장소엔 미포함).
