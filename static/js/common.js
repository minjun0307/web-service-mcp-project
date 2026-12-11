// 모든 화면이 함께 쓰는 도우미: API 호출, DOM 생성, AI 결과 표시

/** fetch 로 JSON API 를 부른다. 실패하면 서버의 error 메시지를 담은 Error 를 던진다. */
async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let data = null;
  try {
    data = await res.json();
  } catch {
    // JSON 이 아닌 응답 (서버가 꺼져 있거나 HTML 오류 페이지)
  }
  if (!res.ok) {
    const err = new Error((data && data.error) || `요청 실패 (HTTP ${res.status})`);
    err.status = res.status;
    err.details = data && data.details;
    throw err;
  }
  return data;
}

function postJson(path, body) {
  return api(path, { method: "POST", body: JSON.stringify(body) });
}

/**
 * 요소를 만든다. 문자열 자식은 텍스트 노드로 들어가므로(innerHTML 미사용)
 * 게시글 · 댓글에 HTML 이 들어 있어도 그대로 글자로 보인다.
 */
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
    else node.setAttribute(key, value);
  }
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : String(child));
  }
  return node;
}

/** "2026-12-10T09:30:00" → "2026-12-10 09:30" */
function formatDate(iso) {
  return iso ? iso.replace("T", " ").slice(0, 16) : "";
}

function tagList(tags) {
  return el("span", { class: "tags" }, ...tags.map((t) => el("span", { class: "tag" }, "#" + t)));
}

/** 입력 오류(details)를 폼 아래 메시지로 보여 준다. */
function showError(target, err) {
  target.replaceChildren(el("p", {}, err.message));
  if (err.details) {
    target.append(el("ul", {}, ...Object.values(err.details).map((m) => el("li", {}, m))));
  }
  target.hidden = false;
}

/**
 * AI 응답을 그린다. 응답 형식: { answer, sources: [{id, title}], tools_used: [str] }
 * 아직 구현 전인 API 는 501 을 돌려주므로 "준비 중" 안내로 보여 준다.
 */
function renderAiResult(container, data) {
  container.replaceChildren();
  container.classList.remove("pending", "error");

  container.append(el("h3", {}, "답변"), el("p", { class: "ai-answer" }, data.answer || "(답변 없음)"));

  const sources = data.sources || [];
  container.append(el("h3", {}, "참고 게시글"));
  if (sources.length === 0) {
    container.append(el("p", { class: "muted" }, "참고한 게시글이 없습니다."));
  } else {
    container.append(
      el(
        "ul",
        { class: "source-list" },
        ...sources.map((s) =>
          el("li", {}, el("a", { href: `/posts/${s.id}` }, `#${s.id} ${s.title}`))
        )
      )
    );
  }

  if (data.tools_used && data.tools_used.length) {
    container.append(
      el("h3", {}, "사용한 tool"),
      el("p", {}, ...data.tools_used.map((t) => el("span", { class: "tool" }, t)))
    );
  }
  container.hidden = false;
}

function renderAiError(container, err) {
  container.replaceChildren();
  const notReady = err.status === 501;
  container.classList.toggle("pending", notReady);
  container.classList.toggle("error", !notReady);
  container.append(
    el("strong", {}, notReady ? "준비 중인 기능입니다" : "요청에 실패했습니다"),
    el("p", {}, err.message)
  );
  container.hidden = false;
}

/** 버튼을 누르는 동안 비활성화하고 문구를 바꾼다. */
async function withBusy(button, busyText, task) {
  const original = button.textContent;
  button.disabled = true;
  button.textContent = busyText;
  try {
    return await task();
  } finally {
    button.disabled = false;
    button.textContent = original;
  }
}
