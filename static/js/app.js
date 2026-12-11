const cohortList = document.getElementById("cohort-list");
const cohortSelect = document.getElementById("cohort");
const curriculumList = document.getElementById("curriculum-list");
const form = document.getElementById("apply-form");
const formMessage = document.getElementById("form-message");
const submitBtn = document.getElementById("submit-btn");

/** 텍스트를 안전하게 넣기 위해 요소를 만드는 헬퍼 (innerHTML 사용 안 함) */
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function setMessage(text, type) {
  formMessage.textContent = text;
  formMessage.className = "form-message " + (type || "");
}

async function loadCurriculum() {
  try {
    const res = await fetch("/api/curriculum");
    if (!res.ok) throw new Error("커리큘럼 응답 오류");
    const weeks = await res.json();

    curriculumList.replaceChildren();
    weeks.forEach((w) => {
      const li = el("li", "week-card");
      li.append(el("div", "week-no", w.week_no + "주"));

      const body = el("div");
      body.append(el("h3", "", w.topic));
      body.append(el("p", "", w.description));
      body.append(el("p", "deliverable", "산출물: " + w.deliverable));
      li.append(body);

      curriculumList.append(li);
    });
  } catch (err) {
    curriculumList.replaceChildren(el("li", "muted", "커리큘럼을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요."));
  }
}

async function loadCohorts() {
  try {
    const res = await fetch("/api/cohorts");
    if (!res.ok) throw new Error("기수 응답 오류");
    const cohorts = await res.json();

    cohortList.replaceChildren();
    cohortSelect.replaceChildren();

    if (cohorts.length === 0) {
      cohortList.append(el("p", "muted", "현재 모집 중인 기수가 없습니다."));
      cohortSelect.append(new Option("모집 중인 기수 없음", ""));
      submitBtn.disabled = true;
      return;
    }

    cohorts.forEach((c) => {
      const card = el("div", "cohort-card");
      card.append(el("h3", "", c.name));
      card.append(el("p", "", "시작일: " + (c.start_date || "추후 공지")));
      card.append(el("p", "", "수강료: " + (c.price !== null ? c.price.toLocaleString("ko-KR") + "원" : "추후 공지")));

      const badge = el("span", "badge", c.remaining > 0 ? "잔여 " + c.remaining + "명" : "마감");
      card.append(el("p", "", ""));
      card.lastChild.append(badge);
      cohortList.append(card);

      cohortSelect.append(new Option(c.name + (c.remaining > 0 ? " (잔여 " + c.remaining + "명)" : " (마감)"), c.id, false, false));
    });
  } catch (err) {
    cohortList.replaceChildren(el("p", "muted", "모집 정보를 불러오지 못했습니다."));
  }
}

/** 입력값을 API 요청 형식으로 바꿉니다. */
function buildPayload() {
  const data = new FormData(form);
  return {
    cohort_id: Number(data.get("cohort_id")),
    name: (data.get("name") || "").trim(),
    phone: (data.get("phone") || "").trim(),
    age_group: data.get("age_group"),
    persona: data.get("persona"),
    consent: form.elements["consent"].checked,
  };
}

/** 422 응답(검증 오류)은 detail이 배열이므로 첫 번째 메시지를 꺼냅니다. */
function extractErrorMessage(body) {
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail) && body.detail.length > 0) {
    const first = body.detail[0];
    const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : "";
    const msg = first.msg.replace(/^Value error, /, "");
    return msg || field + " 값을 확인해 주세요.";
  }
  return "신청 중 문제가 발생했습니다. 다시 시도해 주세요.";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setMessage("", "");

  if (!form.reportValidity()) return;

  submitBtn.disabled = true;
  submitBtn.textContent = "신청 중...";

  try {
    const res = await fetch("/api/enrollments", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload()),
    });
    const body = await res.json();

    if (res.status === 201) {
      setMessage(body.message, "ok");
      form.reset();
      await loadCohorts();
    } else {
      setMessage(extractErrorMessage(body), "error");
    }
  } catch (err) {
    setMessage("네트워크 연결을 확인한 뒤 다시 시도해 주세요.", "error");
  } finally {
    submitBtn.textContent = "신청하기";
    submitBtn.disabled = false;
  }
});

loadCurriculum();
loadCohorts();
