// 게시글 상세 화면: GET /api/posts/<id>, POST /api/posts/<id>/comments, AI 요약 버튼

const postId = Number(location.pathname.split("/").pop());
const commentList = document.getElementById("comment-list");
const commentCount = document.getElementById("comment-count");

function commentItem(c) {
  return el(
    "li",
    {},
    el("div", { class: "meta" }, el("strong", {}, c.author), el("span", {}, formatDate(c.created_at))),
    el("p", { class: "comment-body" }, c.body)
  );
}

function updateCommentCount() {
  commentCount.textContent = `(${commentList.children.length})`;
}

async function loadPost() {
  const status = document.getElementById("status");
  try {
    const post = await api(`/api/posts/${postId}`);
    document.title = `${post.title} - 정글 게시판`;
    document.getElementById("post-title").textContent = post.title;
    document.getElementById("post-author").textContent = post.author;
    document.getElementById("post-date").textContent = formatDate(post.created_at);
    document.getElementById("post-tags").replaceChildren(tagList(post.tags));
    document.getElementById("post-body").textContent = post.body;

    commentList.replaceChildren(...post.comments.map(commentItem));
    updateCommentCount();

    status.hidden = true;
    document.getElementById("post").hidden = false;
    document.getElementById("comments-section").hidden = false;
  } catch (err) {
    status.textContent =
      err.status === 404 ? "게시글을 찾을 수 없습니다." : "게시글을 불러오지 못했습니다: " + err.message;
    status.classList.add("error-text");
  }
}

document.getElementById("comment-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const fields = form.elements;
  const errorBox = document.getElementById("comment-error");
  errorBox.hidden = true;
  try {
    await withBusy(form.querySelector("button[type=submit]"), "등록 중…", async () => {
      const comment = await postJson(`/api/posts/${postId}/comments`, {
        author: fields.author.value,
        body: fields.body.value,
      });
      commentList.append(commentItem(comment));
      updateCommentCount();
      fields.body.value = "";
    });
  } catch (err) {
    showError(errorBox, err);
  }
});

document.getElementById("summary-btn").addEventListener("click", async (event) => {
  const result = document.getElementById("summary-result");
  try {
    const data = await withBusy(event.currentTarget, "요약 중…", () =>
      postJson(`/api/posts/${postId}/summary`, {})
    );
    renderAiResult(result, data);
  } catch (err) {
    renderAiError(result, err);
  }
});

loadPost();
