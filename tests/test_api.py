"""게시판 API 테스트. 실행: python -m unittest -v (프로젝트 루트에서)

테스트마다 임시 폴더에 새 DB 를 만들고 시드 데이터(35개)를 넣은 상태에서 시작한다.
"""
import tempfile
import unittest
from pathlib import Path

from app import create_app

SEED_COUNT = 35


class BoardApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.app = create_app(Path(self.tmp.name) / "test.db")
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    # ---------- 목록 · 상세 ----------
    def test_list_posts_returns_seed_newest_first(self):
        res = self.client.get("/api/posts")
        self.assertEqual(res.status_code, 200)
        posts = res.get_json()
        self.assertEqual(len(posts), SEED_COUNT)
        self.assertEqual(posts[0]["id"], 35)  # 가장 최근 글
        dates = [p["created_at"] for p in posts]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertEqual(
            set(posts[0]), {"id", "title", "author", "tags", "created_at", "comment_count"}
        )

    def test_get_post_includes_tags_and_comments_in_order(self):
        post = self.client.get("/api/posts/8").get_json()
        self.assertEqual(post["title"], "프로세스와 스레드의 차이 정리")
        self.assertEqual(post["tags"], ["OS", "process", "thread", "context-switch"])
        self.assertEqual(len(post["comments"]), 4)
        times = [c["created_at"] for c in post["comments"]]
        self.assertEqual(times, sorted(times))

    def test_get_missing_post_is_404_json(self):
        res = self.client.get("/api/posts/9999")
        self.assertEqual(res.status_code, 404)
        self.assertIn("error", res.get_json())

    # ---------- 작성 ----------
    def test_create_post_normalizes_tags_and_shows_in_list(self):
        res = self.client.post(
            "/api/posts",
            json={
                "author": " student99 ",
                "title": " 문맥 교환 비용 질문 ",
                "body": "스레드 전환이 왜 더 가벼운가요?",
                "tags": " #OS , thread, os, ,",
            },
        )
        self.assertEqual(res.status_code, 201)
        post = res.get_json()
        self.assertEqual(post["title"], "문맥 교환 비용 질문")
        self.assertEqual(post["author"], "student99")
        self.assertEqual(post["tags"], ["OS", "thread"])  # '#' 제거, 대소문자 무시 중복 제거
        self.assertEqual(post["comments"], [])

        first = self.client.get("/api/posts").get_json()[0]
        self.assertEqual(first["id"], post["id"])

    def test_create_post_accepts_tag_list(self):
        res = self.client.post(
            "/api/posts",
            json={"author": "a", "title": "t", "body": "b", "tags": ["rag", "new-tag"]},
        )
        self.assertEqual(res.status_code, 201)
        # 기존 태그 "RAG" 와 같은 태그로 묶인다
        self.assertEqual(res.get_json()["tags"], ["RAG", "new-tag"])

    def test_create_post_requires_fields(self):
        res = self.client.post("/api/posts", json={"author": "a", "title": "   "})
        self.assertEqual(res.status_code, 400)
        details = res.get_json()["details"]
        self.assertEqual(set(details), {"title", "body"})

    def test_create_post_rejects_bad_tags(self):
        res = self.client.post(
            "/api/posts", json={"author": "a", "title": "t", "body": "b", "tags": 123}
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("tags", res.get_json()["details"])

        too_many = ",".join(f"t{i}" for i in range(11))
        res = self.client.post(
            "/api/posts", json={"author": "a", "title": "t", "body": "b", "tags": too_many}
        )
        self.assertEqual(res.status_code, 400)

    def test_create_post_rejects_too_long_title(self):
        res = self.client.post(
            "/api/posts", json={"author": "a", "title": "가" * 201, "body": "b"}
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("title", res.get_json()["details"])

    def test_create_post_requires_json_object(self):
        res = self.client.post("/api/posts", data="not json", content_type="text/plain")
        self.assertEqual(res.status_code, 400)
        res = self.client.post("/api/posts", json=["list"])
        self.assertEqual(res.status_code, 400)

    # ---------- 댓글 ----------
    def test_add_comment(self):
        res = self.client.post(
            "/api/posts/1/comments", json={"author": "student20", "body": "좋은 질문이네요"}
        )
        self.assertEqual(res.status_code, 201)
        comment = res.get_json()
        self.assertEqual(comment["body"], "좋은 질문이네요")

        post = self.client.get("/api/posts/1").get_json()
        self.assertEqual(post["comments"][-1]["id"], comment["id"])

    def test_add_comment_to_missing_post_is_404(self):
        res = self.client.post("/api/posts/9999/comments", json={"author": "a", "body": "b"})
        self.assertEqual(res.status_code, 404)

    def test_add_comment_requires_fields(self):
        res = self.client.post("/api/posts/1/comments", json={"author": "a"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("body", res.get_json()["details"])

    # ---------- AI 자리 · 기타 ----------
    def test_ai_endpoints_are_not_implemented_yet(self):
        for path in ("/api/rag/ask", "/api/agent/run", "/api/posts/1/summary"):
            res = self.client.post(path, json={})
            self.assertEqual(res.status_code, 501, path)
            self.assertIn("error", res.get_json())

    def test_unknown_api_path_returns_json(self):
        res = self.client.get("/api/nope")
        self.assertEqual(res.status_code, 404)
        self.assertIn("error", res.get_json())

        res = self.client.delete("/api/posts")
        self.assertEqual(res.status_code, 405)
        self.assertIn("error", res.get_json())

    def test_pages_are_served(self):
        for path in ("/", "/posts/1", "/write", "/assistant"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, path)
            self.assertIn("text/html", res.content_type)
            res.close()

    def test_unknown_page_is_404(self):
        res = self.client.get("/posts/abc")
        self.assertEqual(res.status_code, 404)


if __name__ == "__main__":
    unittest.main()
