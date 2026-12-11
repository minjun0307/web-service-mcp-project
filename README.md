# web-service-mcp-project

**AI 게시판 도우미**: 정글 학습 Q&A 게시판 위에 AI 도우미(RAG · MCP · Agent)를 붙이는 개인 프로젝트입니다.

> **진행 상황 (Day 1)**: 게시판 웹앱(목록 · 상세 · 작성 · 댓글)과 시드 데이터 35개 완료.
> AI 화면(AI 도우미, AI 요약 버튼, AI로 점검 버튼)은 화면과 API 자리만 있고, 서버는 아직 `501 Not Implemented` 를 돌려줍니다.
> RAG · MCP · Agent 는 다음 단계에서 구현합니다.

## 사용 기술

| 영역 | 기술 |
|---|---|
| Frontend | HTML + CSS + JavaScript (fetch), 빌드 도구 없음 |
| Backend | Flask 3 |
| Database | SQLite (파이썬 내장 `sqlite3`, 설치 불필요) |
| 테스트 | `unittest` (표준 라이브러리) |
| AI | (예정) LLM API, 임베딩, 벡터 검색 |

## 실행 방법

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

브라우저에서 http://127.0.0.1:5000 을 엽니다.

- 처음 실행하면 `board.db` 를 만들고 `data/seed_posts.json` 의 게시글 35개를 넣습니다.
- DB 를 시드 상태로 되돌리려면 서버를 끄고 `python seed.py` 를 실행합니다.
- 테스트: `python -m unittest -v`

환경 변수: 아직 없음. (LLM API 키는 RAG 단계에서 추가 예정)

## 웹 화면

| 화면 | 주소 | 기능 |
|---|---|---|
| 게시글 목록 | `/` | 번호, 제목(댓글 수), 작성자, 태그, 작성일. 최신 글이 위 |
| 게시글 상세 | `/posts/<id>` | 본문, 태그, 댓글 목록, 댓글 작성, **AI 요약** 버튼 (구현 전) |
| 글쓰기 | `/write` | 작성자, 제목, 본문, 태그(쉼표 구분) 입력 후 저장, **AI로 점검** 버튼 (구현 전) |
| AI 도우미 | `/assistant` | 질문 입력, 방식 선택(게시판 질문 RAG / Agent 요청), 답변 · 참고 게시글 · 사용한 tool 표시 영역 (구현 전) |

## API 목록

| Method | Path | 역할 | 상태 |
|---|---|---|---|
| GET | `/api/posts` | 게시글 목록 (본문 제외, 댓글 수 포함) | 완료 |
| GET | `/api/posts/<id>` | 게시글 상세 (본문, 태그, 댓글) | 완료 |
| POST | `/api/posts` | 게시글 작성 | 완료 |
| POST | `/api/posts/<id>/comments` | 댓글 작성 | 완료 |
| POST | `/api/rag/ask` | 게시판 데이터 기반 질문 답변 | 501 (예정) |
| POST | `/api/agent/run` | 자연어 요청으로 Agent 실행 | 501 (예정) |
| POST | `/api/posts/<id>/summary` | 게시글 · 댓글 AI 요약 | 501 (예정) |

### 요청 · 응답 예시

```http
POST /api/posts
Content-Type: application/json

{"author": "student01", "title": "문맥 교환 비용 질문", "body": "...", "tags": "OS, thread"}
```

- `tags` 는 문자열 목록(`["OS", "thread"]`) 또는 쉼표로 구분한 문자열 모두 받습니다.
  앞뒤 공백과 `#` 을 지우고, 대소문자를 무시하고 중복을 없앱니다 (최대 10개, 각 30자 이하).
- 성공하면 `201` 과 저장된 게시글(상세 형식)을 돌려줍니다.

오류 응답은 모두 같은 형식입니다.

```json
{"error": "입력값을 확인하세요.", "details": {"title": "제목: 필수 입력입니다."}}
```

| 상태 코드 | 경우 |
|---|---|
| 400 | JSON 이 아니거나, 필수 값 누락 · 길이 초과 · 태그 형식 오류 |
| 404 | 없는 게시글, 없는 API 경로 |
| 405 | 허용되지 않는 메서드 |
| 501 | 아직 구현되지 않은 AI API |

AI API 는 구현 후 `{"answer": "...", "sources": [{"id": 8, "title": "..."}], "tools_used": ["search_posts"]}` 형식으로 응답하도록 화면이 만들어져 있습니다.

## 데이터 구조

SQLite 테이블 4개 (`schema.sql`).

```
posts (id, title, body, author, created_at)
comments (id, post_id → posts.id, author, body, created_at)
tags (id, name UNIQUE COLLATE NOCASE)      -- "RAG" 와 "rag" 는 같은 태그
post_tags (post_id → posts.id, tag_id → tags.id)
```

시드 데이터 `data/seed_posts.json` 은 과제 문서의 게시글 JSON 형식을 그대로 따릅니다.

- 게시글 35개, 댓글 78개, 기간 2026-11-16 ~ 2026-12-10
- 주제: 알고리즘(11/16 주), 운영체제 · 네트워크(11/23 주), 프로젝트 회고 · C(11/29 ~ 12/2), RAG · LLM · MCP · Agent(12/7 ~ 12/10)
- 이후 단계를 위해 넣어 둔 글
  - 통합 시나리오 "문맥 교환 비용" 초안과 겹치는 글: #8 프로세스와 스레드의 차이 정리, #9 문맥 교환 비용 측정
  - 긴 본문(chunk 분할 대상): #7, #8, #20, #21
  - 논쟁이 있는 댓글(운영자 보조 대상): #11, #25, #35

## 파일 구조

```
app.py               Flask 앱: 화면 라우트 + API + 입력값 검증
db.py                SQLite 접근 함수 (Flask 와 무관 → RAG · MCP tool 에서 재사용)
schema.sql           테이블 정의
seed.py              DB 초기화 + 시드
data/seed_posts.json 시드 게시글 35개
pages/               index.html, post.html, write.html, assistant.html
static/css/style.css
static/js/           common.js(공통 도우미), list.js, detail.js, write.js, assistant.js
tests/test_api.py    API 테스트 16개
```

## 앞으로 채울 내용

- RAG 구현 방식 (문서 변환, chunking, embedding, top-k 검색, 출처 표시, 근거 부족 처리)
- MCP tool 목록 (입력값 검증, 오류 응답, 호출 로그)
- Agent 처리 흐름 (요청 유형 분류, 최대 반복, 반복 호출 방지, 실행 로그)
- 통합 시나리오 실행 결과
- 테스트 질문 5개와 결과
- 구현하며 배운 점, 한계점과 개선 아이디어
