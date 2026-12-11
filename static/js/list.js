// 게시글 목록 화면: GET /api/posts

(async function loadList() {
  const status = document.getElementById("status");
  try {
    const posts = await api("/api/posts");
    const rows = document.getElementById("post-rows");
    for (const p of posts) {
      const titleCell = el("td", { class: "title" }, el("a", { href: `/posts/${p.id}` }, p.title));
      if (p.comment_count > 0) {
        titleCell.append(el("span", { class: "comment-count", title: "댓글 수" }, `[${p.comment_count}]`));
      }
      rows.append(
        el(
          "tr",
          {},
          el("td", { class: "num" }, p.id),
          titleCell,
          el("td", { class: "author" }, p.author),
          el("td", {}, tagList(p.tags)),
          el("td", { class: "date" }, formatDate(p.created_at))
        )
      );
    }
    status.textContent = `전체 ${posts.length}개`;
    document.getElementById("post-table").hidden = false;
  } catch (err) {
    status.textContent = "목록을 불러오지 못했습니다: " + err.message;
    status.classList.add("error-text");
  }
})();
