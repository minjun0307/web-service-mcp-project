// 글쓰기 화면: POST /api/posts 로 저장, "AI로 점검" 은 POST /api/agent/run (통합 시나리오)

const form = document.getElementById("write-form");
const fields = form.elements;

function readDraft() {
  return {
    author: fields.author.value,
    title: fields.title.value,
    body: fields.body.value,
    tags: fields.tags.value, // 서버가 쉼표로 나눠 정리한다
  };
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const errorBox = document.getElementById("write-error");
  errorBox.hidden = true;
  try {
    const post = await withBusy(form.querySelector("button[type=submit]"), "저장 중…", () =>
      postJson("/api/posts", readDraft())
    );
    location.href = `/posts/${post.id}`;
  } catch (err) {
    showError(errorBox, err);
  }
});

document.getElementById("check-btn").addEventListener("click", async (event) => {
  const result = document.getElementById("check-result");
  const draft = readDraft();
  if (!draft.title.trim() && !draft.body.trim()) {
    renderAiError(result, new Error("점검하려면 제목이나 본문을 먼저 입력하세요."));
    return;
  }
  try {
    const data = await withBusy(event.currentTarget, "점검 중…", () =>
      postJson("/api/agent/run", {
        message: "이 초안을 게시판에 올려도 될지 점검해줘. 중복 가능성, 관련 게시글, 개선된 제목, 추천 태그를 알려줘.",
        draft: { title: draft.title, body: draft.body, tags: draft.tags },
      })
    );
    renderAiResult(result, data);
  } catch (err) {
    renderAiError(result, err);
  }
});
