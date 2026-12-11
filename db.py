"""SQLite 연결과 게시판 데이터 접근 함수.

Flask 와 무관한 순수 함수로 두어, 나중에 RAG 문서 변환 · MCP tool 에서도 그대로 쓸 수 있게 한다.
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "board.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
SEED_PATH = BASE_DIR / "data" / "seed_posts.json"


def connect(db_path=DEFAULT_DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn):
    """테이블이 없으면 만든다."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def now_iso():
    return datetime.now().replace(microsecond=0).isoformat()


def is_empty(conn):
    return conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == 0


def _tags_by_post(conn, post_id=None):
    """{post_id: [태그 이름, ...]} — 태그는 입력한 순서대로."""
    sql = """
        SELECT pt.post_id, t.name
        FROM post_tags pt JOIN tags t ON t.id = pt.tag_id
    """
    params = ()
    if post_id is not None:
        sql += " WHERE pt.post_id = ?"
        params = (post_id,)
    sql += " ORDER BY pt.rowid"
    result = {}
    for row in conn.execute(sql, params):
        result.setdefault(row["post_id"], []).append(row["name"])
    return result


def list_posts(conn):
    """목록용: 본문 없이 제목 · 작성자 · 태그 · 작성일 · 댓글 수. 최신 글이 먼저."""
    rows = conn.execute(
        """
        SELECT p.id, p.title, p.author, p.created_at,
               (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
        FROM posts p
        ORDER BY p.created_at DESC, p.id DESC
        """
    ).fetchall()
    tags = _tags_by_post(conn)
    return [{**dict(row), "tags": tags.get(row["id"], [])} for row in rows]


def get_post(conn, post_id):
    """상세용: 본문, 태그, 댓글까지. 없으면 None."""
    row = conn.execute(
        "SELECT id, title, body, author, created_at FROM posts WHERE id = ?",
        (post_id,),
    ).fetchone()
    if row is None:
        return None
    post = dict(row)
    post["tags"] = _tags_by_post(conn, post_id).get(post_id, [])
    post["comments"] = [
        dict(c)
        for c in conn.execute(
            """
            SELECT id, author, body, created_at FROM comments
            WHERE post_id = ? ORDER BY created_at, id
            """,
            (post_id,),
        )
    ]
    return post


def create_post(conn, title, body, author, tags, created_at=None, post_id=None):
    """글을 저장하고 id 를 돌려준다. post_id 를 주면 그 id 로 저장(시드용)."""
    cur = conn.execute(
        "INSERT INTO posts (id, title, body, author, created_at) VALUES (?, ?, ?, ?, ?)",
        (post_id, title, body, author, created_at or now_iso()),
    )
    new_id = cur.lastrowid
    for name in tags:
        conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
        tag_id = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()["id"]
        conn.execute(
            "INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)",
            (new_id, tag_id),
        )
    return new_id


def add_comment(conn, post_id, author, body, created_at=None):
    """댓글을 저장하고 저장된 댓글을 돌려준다."""
    created_at = created_at or now_iso()
    cur = conn.execute(
        "INSERT INTO comments (post_id, author, body, created_at) VALUES (?, ?, ?, ?)",
        (post_id, author, body, created_at),
    )
    return {"id": cur.lastrowid, "author": author, "body": body, "created_at": created_at}


def post_exists(conn, post_id):
    return conn.execute("SELECT 1 FROM posts WHERE id = ?", (post_id,)).fetchone() is not None


def seed(conn, seed_path=SEED_PATH):
    """시드 JSON(과제 문서의 게시글 형식)을 DB 에 넣는다. 넣은 글 수를 돌려준다."""
    posts = json.loads(Path(seed_path).read_text(encoding="utf-8"))
    for p in posts:
        create_post(conn, p["title"], p["body"], p["author"], p["tags"], p["created_at"], p["id"])
        for c in p.get("comments", []):
            add_comment(conn, p["id"], c["author"], c["body"], c["created_at"])
    conn.commit()
    return len(posts)
