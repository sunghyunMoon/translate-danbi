# 아내 맥북 세팅 가이드 — Claude 데스크톱(Cowork) 자동 학습

> 목표: 아내가 DeepL 한글 문장을 다듬을 때마다, Claude가 브레인 파일을
> **자동으로 갱신**하게 만들기. (Max 플랜 필요 — 확인됨)
> 이 세팅은 **남편이 아내 맥북에서 한 번** 해주면 됩니다.

## 0. 미리 준비
- 아내 Claude 계정: **Max 플랜** (Cowork 사용 가능)
- 맥북에 git 설치 여부 확인: 터미널에서 `git --version`

## 1. 브레인 폴더 내려받기 (클론)
아내 맥북 터미널에서:
```bash
cd ~/Documents
git clone https://github.com/sunghyunMoon/translate-danbi.git
```
→ `~/Documents/translate-danbi/` 폴더가 생기고, 안에 `brain/`이 있음.

## 2. Claude 데스크톱 앱 설치 & 로그인
1. https://claude.com/download 에서 **Mac용 데스크톱 앱** 다운로드·설치.
2. 아내 **Max 계정**으로 로그인.

## 3. Cowork 프로젝트 만들기 + 폴더 연결
1. 앱에서 **Cowork** 탭 열기 → **새 프로젝트**.
2. **"내 컴퓨터의 기존 폴더 사용"** 선택 → `~/Documents/translate-danbi` 연결.
   - 이제 Claude가 이 폴더의 파일을 **읽고 쓸 수** 있음.
3. 프로젝트 **Instructions(지침)** 칸에:
   `brain/custom_instructions_cowork.md` 의 **본문 전체**를 붙여넣기.
   (`---` 윗줄 안내문은 빼고, 그 아래 본문부터)

## 4. 작동 확인 (테스트)
프로젝트 채팅에 이렇게 입력:
```
브레인 파일들을 읽고, 너가 학습한 아내 스타일을 3줄로 요약해줘.
```
→ Claude가 `style_guide.md` 등을 읽고 요약하면 **연결 성공**.

이어서 학습 테스트:
```
DeepL 문장: "그는 매우 화가 났다."
```
→ Claude가 교정안을 주고, 아내가 다르게 고치면 → Claude가
`glossary.yaml`/`exemplars.jsonl`에 **직접 추가**하는지 확인. (파일을 열어보면 한 줄 늘어 있음)

## 5. 일상 사용
- Cowork 프로젝트 채팅에 **DeepL 한글 문장을 한 줄씩** 붙여넣기 → 교정안 받기 →
  최종 결정. 다르게 고치면 브레인이 자동으로 자람.
- 가끔 남편이 터미널에서 백업:
  ```bash
  cd ~/Documents/translate-danbi
  git add -A && git commit -m "brain 업데이트" && git push
  ```
  (push엔 sunghyunMoon 계정 로그인 필요)

## 주의
- Cowork은 **파일 삭제 시에만** 허락을 물음. 우리 용도는 "추가"라 매끄러움.
- 폴더를 연결했으니 그 폴더 밖 파일은 건드리지 않음(안전).
- 데스크톱 프로젝트는 클라우드 동기화가 없음 → **git이 백업·동기화** 역할.

## 문제 해결
- "폴더 연결" 옵션이 안 보이면: 앱 최신 버전인지 확인, 또는 Max 로그인 확인.
- Claude가 파일을 못 읽으면: 프로젝트에 폴더가 제대로 연결됐는지 재확인.
