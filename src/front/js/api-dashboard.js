/*
 * API 문서 및 실습 대시보드.
 *
 * - "API 명세서"와 "스킬 가이드" 탭: 백엔드 /api/docs/{name}이 준 마크다운 원문을 화면에 그립니다.
 * - "API 실습" 탭: /openapi.json에서 엔드포인트 목록을 읽고, 조회(GET) 요청만 바로 실행합니다.
 *
 * 보안 원칙: 문서 내용은 외부 입력으로 보고 innerHTML을 쓰지 않습니다.
 * 모든 노드는 createElement와 textContent로만 만듭니다. (src/front 규칙)
 */

const dashboardRoot = document.getElementById("api-docs");
const dashboardTabs = dashboardRoot.querySelectorAll(".docs-tab");
const dashboardPanels = {
  api: document.getElementById("docs-panel-api"),
  skill: document.getElementById("docs-panel-skill"),
  lab: document.getElementById("docs-panel-lab"),
};
// 한 번 불러온 탭은 다시 요청하지 않습니다. 탭을 누를 때마다 서버를 치지 않게 하기 위해서입니다.
const loadedTabs = new Set();

/** 마크다운 소스 파일 맨 위의 YAML 머리말(---로 감싼 부분)은 화면에 보여 줄 내용이 아니므로 뗍니다. */
function stripFrontMatter(text) {
  if (!text.startsWith("---")) return text;
  const end = text.indexOf("\n---", 3);
  if (end === -1) return text;
  return text.slice(end + 4);
}

/** 인라인 문법(`코드`, **굵게**)만 처리합니다. 나머지는 모두 텍스트로 넣습니다. */
function appendInline(parent, text) {
  text.split(/(`[^`]+`|\*\*[^*]+\*\*)/).forEach((part) => {
    if (!part) return;
    if (part.length > 2 && part.startsWith("`") && part.endsWith("`")) {
      parent.append(el("code", "", part.slice(1, -1)));
    } else if (part.length > 4 && part.startsWith("**") && part.endsWith("**")) {
      parent.append(el("strong", "", part.slice(2, -2)));
    } else {
      parent.append(document.createTextNode(part));
    }
  });
}

/** 표 한 줄을 셀 배열로 나눕니다. 양 끝의 | 는 없어도 됩니다. */
function splitTableRow(row) {
  return row.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
}

/** 표 구분선(|---|---|) 줄인지 확인합니다. */
function isTableSeparator(line) {
  return /^\s*\|?[\s|:-]+$/.test(line) && line.includes("-");
}

/** 다음 블록이 시작되는 줄인지 확인합니다. 문단을 모을 때 이 줄에서 멈춥니다. */
function startsBlock(line) {
  return /^(#{1,6}\s|```|>\s?|[-*]\s|\d+\.\s|---+$|\|)/.test(line.trim());
}

/**
 * 마크다운 원문을 container 아래에 DOM으로 그립니다.
 * 지원 범위: 제목, 문단, 목록, 표, 코드 블록, 인용, 구분선, 인라인 코드·굵은 글씨.
 * 링크와 이미지는 지원하지 않습니다. 문서에 쓰지 않았기 때문입니다.
 */
function renderMarkdown(text, container) {
  const lines = stripFrontMatter(text).replace(/\r\n/g, "\n").split("\n");
  const out = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (trimmed === "") {
      i++;
      continue;
    }

    // 코드 블록: 닫는 ``` 까지 그대로 모아 pre > code로 만듭니다. 내부의 문법은 해석하지 않습니다.
    if (trimmed.startsWith("```")) {
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      i++; // 닫는 ``` 건너뜀
      const pre = el("pre", "md-code");
      pre.append(el("code", "", codeLines.join("\n")));
      out.push(pre);
      continue;
    }

    // 제목: # 은 h2부터 시작합니다. 페이지 제목(h1)은 섹션 제목이 이미 맡고 있기 때문입니다.
    const heading = trimmed.match(/^(#{1,6})\s+(.*)$/);
    if (heading) {
      const level = Math.min(heading[1].length + 1, 6);
      const h = document.createElement("h" + level);
      appendInline(h, heading[2]);
      out.push(h);
      i++;
      continue;
    }

    if (/^---+$/.test(trimmed)) {
      out.push(document.createElement("hr"));
      i++;
      continue;
    }

    // 표: 현재 줄에 | 가 있고 다음 줄이 구분선이면 표입니다.
    if (trimmed.includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
      const table = document.createElement("table");
      table.className = "md-table";
      const thead = document.createElement("thead");
      const headRow = document.createElement("tr");
      splitTableRow(line).forEach((cell) => {
        const th = document.createElement("th");
        appendInline(th, cell);
        headRow.append(th);
      });
      thead.append(headRow);
      table.append(thead);

      const tbody = document.createElement("tbody");
      i += 2; // 헤더와 구분선 건너뜀
      while (i < lines.length && lines[i].trim().includes("|") && lines[i].trim() !== "") {
        const tr = document.createElement("tr");
        splitTableRow(lines[i]).forEach((cell) => {
          const td = document.createElement("td");
          appendInline(td, cell);
          tr.append(td);
        });
        tbody.append(tr);
        i++;
      }
      table.append(tbody);
      out.push(table);
      continue;
    }

    // 인용: 연속된 > 줄을 한 blockquote로 묶습니다.
    if (trimmed.startsWith(">")) {
      const quote = document.createElement("blockquote");
      const quoteLines = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
        i++;
      }
      const p = document.createElement("p");
      appendInline(p, quoteLines.join(" "));
      quote.append(p);
      out.push(quote);
      continue;
    }

    // 목록: 같은 종류(순서 없음/순서 있음)의 항목을 연속으로 모읍니다.
    const bulletMatch = /^[-*]\s+/.test(trimmed);
    const numberMatch = /^\d+\.\s+/.test(trimmed);
    if (bulletMatch || numberMatch) {
      const list = document.createElement(numberMatch ? "ol" : "ul");
      const itemPattern = numberMatch ? /^\d+\.\s+/ : /^[-*]\s+/;
      while (i < lines.length && itemPattern.test(lines[i].trim())) {
        const li = document.createElement("li");
        appendInline(li, lines[i].trim().replace(itemPattern, ""));
        list.append(li);
        i++;
      }
      out.push(list);
      continue;
    }

    // 문단: 빈 줄이나 다른 블록의 시작 전까지 한 문단으로 모읍니다.
    const paragraphLines = [];
    while (i < lines.length && lines[i].trim() !== "" && !startsBlock(lines[i])) {
      paragraphLines.push(lines[i].trim());
      i++;
    }
    if (paragraphLines.length === 0) {
      // 어떤 블록에도 해당하지 않는 줄이 무한 루프를 만들지 않도록 한 줄만 문단으로 넣고 넘어갑니다.
      paragraphLines.push(lines[i].trim());
      i++;
    }
    const p = document.createElement("p");
    appendInline(p, paragraphLines.join(" "));
    out.push(p);
  }

  container.replaceChildren(...out);
}

/** 백엔드 문서 API를 불러와 탭 패널에 그립니다. */
async function loadDocument(name, panel) {
  panel.replaceChildren(el("p", "muted", "문서를 불러오는 중입니다..."));
  try {
    const res = await fetch("/api/docs/" + name);
    const body = await res.json();
    if (!res.ok) {
      panel.replaceChildren(el("p", "muted", body.detail || "문서를 불러오지 못했습니다."));
      return;
    }
    const wrap = el("div", "md-body");
    renderMarkdown(body.content, wrap);
    panel.replaceChildren(wrap);
  } catch (err) {
    panel.replaceChildren(el("p", "muted", "네트워크 연결을 확인한 뒤 다시 시도해 주세요."));
  }
}

/** 실습 탭용 카드 한 장. 조회(GET)만 호출 버튼을 줍니다. */
function buildEndpointCard(method, path, operation) {
  const card = el("article", "endpoint-card");

  const head = el("div", "endpoint-head");
  head.append(el("span", "method method-" + method, method.toUpperCase()));
  head.append(el("code", "endpoint-path", path));
  card.append(head);
  card.append(el("p", "endpoint-desc", operation.summary || "설명 없음"));

  if (method !== "get") {
    card.append(el("p", "muted", "저장을 일으키는 요청이라 이 화면에서는 호출하지 않습니다. 수강 신청 폼에서 실행하세요."));
    return card;
  }
  if (path.includes("{")) {
    card.append(el("p", "muted", "경로에 값을 넣어야 해서 이 화면에서는 호출하지 않습니다."));
    return card;
  }

  const result = el("pre", "endpoint-result");
  result.hidden = true;
  const button = el("button", "btn btn-small", "호출해 보기");
  button.type = "button";
  button.addEventListener("click", async () => {
    button.disabled = true;
    try {
      const res = await fetch(path);
      const body = await res.json().catch(() => null);
      // 응답 본문은 textContent로만 넣어, 서버가 준 문자열이 HTML로 해석되지 않게 합니다.
      result.textContent = "상태 " + res.status + "\n" + JSON.stringify(body, null, 2);
    } catch (err) {
      result.textContent = "요청에 실패했습니다. 서버 연결을 확인해 주세요.";
    } finally {
      result.hidden = false;
      button.disabled = false;
    }
  });
  card.append(button, result);
  return card;
}

/*
 * ---------- 실행 및 테스트 ----------
 * 각 시나리오는 "이 요청에 이 결과가 나와야 한다"는 기대를 적고, 실제 응답과 비교합니다.
 *
 * 안전 원칙: 데이터를 저장하는 요청은 넣지 않습니다.
 * POST 시나리오는 모두 검증 단계(422)나 기수 확인 단계(409)에서 막히므로 DB에 아무것도 쓰지 않습니다.
 * 실제 신청이 성공하는지는 서버 쪽 테스트(tests/test_api.py)가 임시 DB로 확인합니다.
 */

/** 시나리오 목록. expectStatus와 check가 모두 맞아야 통과입니다. check는 문제가 없으면 null, 있으면 설명 문자열을 돌려줍니다. */
function buildScenarios() {
  // 저장이 일어나지 않도록 기수 번호는 존재하지 않는 값(999999)을 씁니다. 기본 입력은 다른 검증을 모두 통과하는 값입니다.
  const validEnrollment = {
    cohort_id: 999999,
    name: "테스트",
    phone: "01000000000",
    age_group: "40대",
    persona: "manager",
    consent: true,
  };
  const withOverrides = (overrides) => Object.assign({}, validEnrollment, overrides);

  return [
    {
      title: "커리큘럼은 1주부터 8주까지 순서대로 나온다",
      method: "GET",
      path: "/api/curriculum",
      expectStatus: 200,
      check: (body) =>
        Array.isArray(body) && body.length === 8 && body.every((week, i) => week.week_no === i + 1)
          ? null
          : "1주부터 8주까지 순서가 맞지 않습니다.",
    },
    {
      title: "모집 기수의 잔여 인원은 정원을 넘지 않는다",
      method: "GET",
      path: "/api/cohorts",
      expectStatus: 200,
      check: (body) =>
        Array.isArray(body) && body.every((cohort) => cohort.remaining <= cohort.capacity)
          ? null
          : "잔여 인원이 정원보다 많은 기수가 있습니다.",
    },
    {
      title: "명세 문서 API는 마크다운 원문을 돌려준다",
      method: "GET",
      path: "/api/docs/api",
      expectStatus: 200,
      check: (body) =>
        typeof body.content === "string" && body.content.includes("# myAIEdu API 명세")
          ? null
          : "명세 문서 내용을 찾지 못했습니다.",
    },
    {
      title: "허용 목록에 없는 문서 이름은 404로 막는다",
      method: "GET",
      path: "/api/docs/unknown",
      expectStatus: 404,
      check: (body) =>
        body.detail === "문서를 찾을 수 없습니다." ? null : "오류 문구가 기대와 다릅니다.",
    },
    {
      title: "휴대폰 번호 형식이 틀리면 422로 막는다",
      method: "POST",
      path: "/api/enrollments",
      body: withOverrides({ phone: "12345678901" }),
      expectStatus: 422,
      check: (body) =>
        JSON.stringify(body).includes("휴대폰 번호 형식이 올바르지 않습니다.")
          ? null
          : "휴대폰 형식 오류 문구가 없습니다.",
    },
    {
      title: "개인정보 동의가 없으면 신청할 수 없다",
      method: "POST",
      path: "/api/enrollments",
      body: withOverrides({ consent: false }),
      expectStatus: 422,
      check: (body) =>
        JSON.stringify(body).includes("동의") ? null : "동의 필요 문구가 없습니다.",
    },
    {
      title: "모집 중이 아닌 기수 번호는 409로 막는다",
      method: "POST",
      path: "/api/enrollments",
      body: withOverrides({}),
      expectStatus: 409,
      check: (body) =>
        body.detail === "모집 중인 기수가 아닙니다." ? null : "오류 문구가 기대와 다릅니다.",
    },
  ];
}

/** 시나리오 하나를 실행하고 결과 객체를 돌려줍니다. 네트워크 오류도 실패로 바꿔 화면에 보여 줍니다. */
async function runScenario(scenario) {
  try {
    const init = { method: scenario.method };
    if (scenario.body) {
      init.headers = { "Content-Type": "application/json" };
      init.body = JSON.stringify(scenario.body);
    }
    const res = await fetch(scenario.path, init);
    const body = await res.json().catch(() => null);
    const actual = "실제 응답: " + res.status + (body && body.detail ? " · " + (typeof body.detail === "string" ? body.detail : "검증 오류") : "");

    if (res.status !== scenario.expectStatus) {
      return { ok: false, message: "기대한 상태 코드는 " + scenario.expectStatus + "입니다.", actual };
    }
    if (body === null) {
      return { ok: false, message: "응답 본문이 JSON이 아닙니다.", actual };
    }
    const problem = scenario.check(body);
    return problem ? { ok: false, message: problem, actual } : { ok: true, message: "통과", actual };
  } catch (err) {
    return { ok: false, message: "서버에 연결하지 못했습니다. 서버가 켜져 있는지 확인해 주세요.", actual: "" };
  }
}

/** 시나리오 한 줄(제목, 실행 버튼, 결과)을 만듭니다. */
function buildScenarioRow(scenario) {
  const item = el("li", "test-item");
  const head = el("div", "test-head");
  head.append(el("span", "test-title", scenario.title));
  const button = el("button", "btn btn-small", "실행");
  button.type = "button";
  head.append(button);
  item.append(head);

  const result = el("p", "test-result", "아직 실행하지 않았습니다.");
  item.append(result);

  // 결과 표시 방식을 한 곳에 모아 두어 개별 실행과 전체 실행이 같은 화면을 씁니다.
  const show = (outcome) => {
    result.className = "test-result " + (outcome.ok ? "ok" : "error");
    result.textContent = (outcome.ok ? "✔ " : "✘ ") + outcome.message + (outcome.actual ? "  (" + outcome.actual + ")" : "");
  };
  const setRunning = () => {
    result.className = "test-result";
    result.textContent = "실행 중...";
  };

  return { item, button, show, setRunning, scenario };
}

/** "실행 및 테스트" 영역 전체를 만듭니다. */
function buildTestSection() {
  const section = el("section", "test-section");
  section.append(el("h3", "", "실행 및 테스트"));
  section.append(
    el(
      "p",
      "muted",
      "버튼을 누르면 실제 API를 호출하고, 기대한 결과와 같은지 바로 보여 줍니다. 이 테스트들은 데이터를 저장하지 않습니다."
    )
  );

  const runAllButton = el("button", "btn", "전체 실행");
  runAllButton.type = "button";
  const summary = el("p", "test-summary", "");
  summary.setAttribute("aria-live", "polite");
  const list = el("ul", "test-list");

  const rows = buildScenarios().map(buildScenarioRow);
  rows.forEach((row) => {
    list.append(row.item);
    row.button.addEventListener("click", async () => {
      row.button.disabled = true;
      row.setRunning();
      row.show(await runScenario(row.scenario));
      row.button.disabled = false;
    });
  });

  runAllButton.addEventListener("click", async () => {
    runAllButton.disabled = true;
    let passed = 0;
    summary.textContent = "전체 실행 중...";
    // 순서대로 실행합니다. 동시에 보내면 결과 순서를 읽기 어렵고 서버에 부담도 커집니다.
    for (const row of rows) {
      row.setRunning();
      const outcome = await runScenario(row.scenario);
      row.show(outcome);
      if (outcome.ok) passed += 1;
    }
    summary.textContent = rows.length + "개 중 " + passed + "개 통과" + (passed === rows.length ? " — 모두 통과했습니다." : " — 실패한 항목을 확인해 주세요.");
    runAllButton.disabled = false;
  });

  section.append(runAllButton, summary, list);
  return section;
}

/** /openapi.json에서 /api 아래 경로만 골라 카드로 그립니다. 화면용 HTML 경로(/)는 뺍니다. */
async function loadLab(panel) {
  panel.replaceChildren(el("p", "muted", "API 목록을 불러오는 중입니다..."));
  try {
    const res = await fetch("/openapi.json");
    if (!res.ok) throw new Error("openapi 응답 오류");
    const spec = await res.json();

    panel.replaceChildren(el("p", "muted", "조회(GET) API는 아래에서 바로 호출해 볼 수 있습니다. 응답은 실제 서버 데이터입니다."));
    panel.append(buildTestSection());
    panel.append(el("h3", "", "API 목록"));
    Object.entries(spec.paths)
      .filter(([path]) => path.startsWith("/api/"))
      .forEach(([path, operations]) => {
        Object.entries(operations).forEach(([method, operation]) => {
          panel.append(buildEndpointCard(method, path, operation));
        });
      });
  } catch (err) {
    // 목록 로딩이 실패해도 테스트 영역은 독립적으로 동작하므로 함께 남깁니다.
    panel.replaceChildren(el("p", "muted", "API 목록을 불러오지 못했습니다."), buildTestSection());
  }
}

const dashboardLoaders = {
  api: () => loadDocument("api", dashboardPanels.api),
  skill: () => loadDocument("skill", dashboardPanels.skill),
  lab: () => loadLab(dashboardPanels.lab),
};

/** 탭을 바꾸고, 처음 열린 탭이면 내용을 불러옵니다. */
function activateTab(key) {
  dashboardTabs.forEach((tab) => {
    const on = tab.dataset.tab === key;
    tab.classList.toggle("is-active", on);
    tab.setAttribute("aria-selected", on ? "true" : "false");
  });
  Object.entries(dashboardPanels).forEach(([name, panel]) => {
    panel.hidden = name !== key;
  });
  if (!loadedTabs.has(key)) {
    loadedTabs.add(key);
    dashboardLoaders[key]();
  }
}

dashboardTabs.forEach((tab) => {
  tab.addEventListener("click", () => activateTab(tab.dataset.tab));
});
activateTab("api");
