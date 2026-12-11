// AI 도우미 화면: 질문 → POST /api/rag/ask (또는 /api/agent/run) → 답변 · 참고 게시글 표시

document.getElementById("ask-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const question = form.elements.question.value;
  const mode = form.elements.mode.value;
  const result = document.getElementById("ask-result");

  const request =
    mode === "agent"
      ? () => postJson("/api/agent/run", { message: question })
      : () => postJson("/api/rag/ask", { question });

  try {
    const data = await withBusy(form.querySelector("button[type=submit]"), "답변 생성 중…", request);
    renderAiResult(result, data);
  } catch (err) {
    renderAiError(result, err);
  }
});
