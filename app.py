"""AI 게시판 도우미 — Flask 서버 (화면 + 게시판 API).

실행: python app.py  →  http://127.0.0.1:5000
DB 파일(board.db)이 비어 있으면 data/seed_posts.json 으로 시드 데이터를 넣는다.
"""
from flask import Flask, g, jsonify, request, send_from_directory

import db

PAGES_DIR = db.BASE_DIR / "pages"

TITLE_MAX = 200
BODY_MAX = 10000
AUTHOR_MAX = 50
COMMENT_MAX = 2000
TAG_MAX_LEN = 30
TAG_MAX_COUNT = 10


def error(status, message, details=None):
    payload = {"error": message}
    if details:
        payload["details"] = details
    return jsonify(payload), status


def clean_text(data, field, label, max_len, errors):
    """필수 문자열 필드: 앞뒤 공백 제거, 빈 값 · 길이 초과는 errors 에 기록."""
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        errors[field] = f"{label}: 필수 입력입니다."
        return None
    value = value.strip()
    if len(value) > max_len:
        errors[field] = f"{label}: {max_len}자 이하로 입력하세요."
    return value


def clean_tags(raw, errors):
    """태그: 리스트 또는 "a, b" 문자열. '#' · 공백 제거, 대소문자 무시 중복 제거."""
    if raw is None:
        return []
    if isinstance(raw, str):
        raw = raw.split(",")
    if not isinstance(raw, list) or not all(isinstance(t, str) for t in raw):
        errors["tags"] = "태그: 문자열 목록 또는 쉼표로 구분한 문자열이어야 합니다."
        return []
    tags, seen = [], set()
    for t in raw:
        name = t.strip().lstrip("#").strip()
        if not name or name.lower() in seen:
            continue
        if len(name) > TAG_MAX_LEN:
            errors["tags"] = f"태그: 각 태그는 {TAG_MAX_LEN}자 이하로 입력하세요."
            return []
        seen.add(name.lower())
        tags.append(name)
    if len(tags) > TAG_MAX_COUNT:
        errors["tags"] = f"태그: 최대 {TAG_MAX_COUNT}개까지 입력할 수 있습니다."
        return []
    return tags


def create_app(db_path=None):
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.json.ensure_ascii = False  # 한글을 \uXXXX 로 바꾸지 않고 그대로 응답
    app.config["DB_PATH"] = str(db_path or db.DEFAULT_DB_PATH)

    conn = db.connect(app.config["DB_PATH"])
    db.init_db(conn)
    if db.is_empty(conn):
        db.seed(conn)
    conn.close()

    def get_conn():
        if "conn" not in g:
            g.conn = db.connect(app.config["DB_PATH"])
        return g.conn

    @app.teardown_appcontext
    def close_conn(exc):
        conn = g.pop("conn", None)
        if conn is not None:
            conn.close()

    # ---------- 화면 ----------
    @app.get("/")
    def page_list():
        return send_from_directory(PAGES_DIR, "index.html")

    @app.get("/posts/<int:post_id>")
    def page_detail(post_id):
        return send_from_directory(PAGES_DIR, "post.html")

    @app.get("/write")
    def page_write():
        return send_from_directory(PAGES_DIR, "write.html")

    @app.get("/assistant")
    def page_assistant():
        return send_from_directory(PAGES_DIR, "assistant.html")

    # ---------- 게시판 API ----------
    @app.get("/api/posts")
    def api_list_posts():
        return jsonify(db.list_posts(get_conn()))

    @app.get("/api/posts/<int:post_id>")
    def api_get_post(post_id):
        post = db.get_post(get_conn(), post_id)
        if post is None:
            return error(404, "게시글을 찾을 수 없습니다.")
        return jsonify(post)

    @app.post("/api/posts")
    def api_create_post():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return error(400, "JSON 객체 형식의 요청 본문이 필요합니다.")
        errors = {}
        title = clean_text(data, "title", "제목", TITLE_MAX, errors)
        body = clean_text(data, "body", "본문", BODY_MAX, errors)
        author = clean_text(data, "author", "작성자", AUTHOR_MAX, errors)
        tags = clean_tags(data.get("tags"), errors)
        if errors:
            return error(400, "입력값을 확인하세요.", errors)

        conn = get_conn()
        post_id = db.create_post(conn, title, body, author, tags)
        conn.commit()
        return jsonify(db.get_post(conn, post_id)), 201

    @app.post("/api/posts/<int:post_id>/comments")
    def api_add_comment(post_id):
        conn = get_conn()
        if not db.post_exists(conn, post_id):
            return error(404, "게시글을 찾을 수 없습니다.")
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return error(400, "JSON 객체 형식의 요청 본문이 필요합니다.")
        errors = {}
        author = clean_text(data, "author", "작성자", AUTHOR_MAX, errors)
        body = clean_text(data, "body", "댓글", COMMENT_MAX, errors)
        if errors:
            return error(400, "입력값을 확인하세요.", errors)

        comment = db.add_comment(conn, post_id, author, body)
        conn.commit()
        return jsonify(comment), 201

    # ---------- AI API (아직 구현 전: 화면 연결용 자리) ----------
    # 구현 후 응답 형식: {"answer": str, "sources": [{"id", "title"}], "tools_used": [str]}
    @app.post("/api/rag/ask")
    def api_rag_ask():
        return error(501, "RAG 질의응답은 아직 구현되지 않았습니다.")

    @app.post("/api/agent/run")
    def api_agent_run():
        return error(501, "Agent 는 아직 구현되지 않았습니다.")

    @app.post("/api/posts/<int:post_id>/summary")
    def api_summarize(post_id):
        return error(501, "AI 요약은 아직 구현되지 않았습니다.")

    # /api 아래의 잘못된 경로 · 메서드도 JSON 으로 오류를 돌려준다
    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return error(404, "존재하지 않는 API 경로입니다.")
        return e

    @app.errorhandler(405)
    def method_not_allowed(e):
        if request.path.startswith("/api/"):
            return error(405, "허용되지 않는 메서드입니다.")
        return e

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=True)
