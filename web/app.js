"use strict";
const staticCatalog = document.documentElement.dataset.catalog;
const $ = (id) => document.getElementById(id);
const paths = {
  compass: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M16.5 7.5l-3 6-6 3 3-6z",
  bookmark: "M6 3h12a1 1 0 0 1 1 1v17l-7-4.6L5 21V4a1 1 0 0 1 1-1Z",
  box: "m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M7 4.8l9 5",
  moon: "M21 13A9 9 0 1 1 11 3 7 7 0 0 0 21 13Z",
  sun: "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4",
  github:
    "M9 22v-4c-4 1-4-2-6-2m12 6v-4a3 3 0 0 0-1-2.3c3.3-.4 6.8-1.6 6.8-7A5 5 0 0 0 19.4 5 4.5 4.5 0 0 0 19.2 1.5S18 1 15 3a14 14 0 0 0-6 0C6 1 4.8 1.5 4.8 1.5A4.5 4.5 0 0 0 4.6 5a5 5 0 0 0-1.4 3.7c0 5.4 3.5 6.6 6.8 7A3 3 0 0 0 9 18",
  search: "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5",
  x: "M6 6l12 12M6 18 18 6",
  left: "m15 18-6-6 6-6",
  right: "m9 18 6-6-6-6",
  layers: "M2 7l10-5 10 5-10 5-10-5Zm0 5 10 5 10-5M2 17l10 5 10-5",
  filter:
    "M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  sort: "M3 5h12M3 11h8m-8 6h5M18 6v14m-4-4 4 4 4-4",
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  list: "M3 5h1m4 0h13M3 12h1m4 0h13M3 19h1m4 0h13",
  refresh: "M3 4v6h6M3 10a9 9 0 1 1 1 7",
  code: "m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
  file: "M6 2h8l5 5v15H5V2zm7 0v6h6M9 12h6m-6 4h4",
  window: "M3 4h18v16H3zM3 9h18M6 6.5h.1m3 0h.1m0 7.5 2 2 4-4",
  book: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  photo: "M3 3h18v18H3zM3 17l5-5 4 4 5-6 4 5M11 8a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  chart: "M3 3v18h18M8 16v-5m5 5V6m5 10v-8",
  check: "M6 2h8l5 5v15H5V2zm7 0v6h6M8 15l2 2 5-5",
  terminal: "M4 6l6 6-6 6m9 0h7",
  spark: "M10 3q1 8 8 9-7 1-8 9-1-8-8-9 7-1 8-9M19 2v6m-3-3h6",
};
function icon(name) {
  if (!Object.hasOwn(paths, name)) name = "box";
  const ns = "http://www.w3.org/2000/svg",
    svg = document.createElementNS(ns, "svg"),
    p = document.createElementNS(ns, "path");
  for (const [k, v] of Object.entries({
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    "stroke-width": "1.8",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    "aria-hidden": "true",
  }))
    svg.setAttribute(k, v);
  p.setAttribute("d", paths[name]);
  svg.append(p);
  return svg;
}
document
  .querySelectorAll("[data-icon]")
  .forEach((el) => el.prepend(icon(el.dataset.icon)));
function add(parent, tag, cls = "", text = "") {
  const n = document.createElement(tag);
  n.className = cls;
  n.textContent = text;
  parent.append(n);
  return n;
}
function button(p, label, fn, cls = "") {
  const b = add(p, "button", cls, label);
  b.onclick = fn;
  return b;
}
function pref(k, fallback) {
  try {
    return JSON.parse(localStorage.getItem("hub." + k)) ?? fallback;
  } catch {
    return fallback;
  }
}
function store(k, v) {
  try {
    localStorage.setItem("hub." + k, JSON.stringify(v));
  } catch {
    notify("浏览器存储不可用，设置仅在本次生效");
  }
}
let timer, dialogReturn = null;
function notify(text) {
  $("toast").textContent = text;
  $("toast").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => ($("toast").hidden = true), 2600);
}
function theme(dark) {
  document.documentElement.classList.toggle("dark", dark);
  $("theme").replaceChildren(icon(dark ? "sun" : "moon"));
}
const storedDark = pref("dark", null);
theme(
  typeof storedDark === "boolean"
    ? storedDark
    : matchMedia("(prefers-color-scheme:dark)").matches,
);
$("theme").onclick = () => {
  const dark = !document.documentElement.classList.contains("dark");
  theme(dark);
  store("dark", dark);
};
const featured = [
  [
    "anthropics/skills",
    "frontend-design",
    "violet",
    "code",
    "设计前端页面和组件，编写带有自定义布局、配色和排版的界面代码。",
  ],
  [
    "anthropics/skills",
    "pdf",
    "red",
    "file",
    "提取 PDF 文本和表格，合并、拆分、旋转文档或填写表单。",
  ],
  [
    "openai/skills",
    "playwright",
    "green",
    "window",
    "在浏览器中自动执行网页操作，验证交互流程并采集页面截图。",
  ],
  [
    "openai/skills",
    "imagegen",
    "blue",
    "photo",
    "根据文字描述生成图像，或对已有图片进行局部编辑和背景替换。",
  ],
  [
    "K-Dense-AI/claude-scientific-skills",
    "literature-review",
    "orange",
    "book",
    "从多个学术数据库检索文献，筛选研究、核查引用并整理综述。",
  ],
  [
    "obra/superpowers",
    "test-driven-development",
    "cyan",
    "check",
    "先编写失败的测试，再实现功能并重构代码，逐步验证预期行为。",
  ],
  [
    "anthropics/skills",
    "xlsx",
    "green",
    "chart",
    "创建和编辑电子表格，清理数据、设置公式并制作图表。",
  ],
  [
    "openai/skills",
    "skill-creator",
    "violet",
    "spark",
    "创建或更新 Agent 技能，组织技能说明、参考资料和脚本。",
  ],
  [
    "anthropics/skills",
    "pptx",
    "orange",
    "layers",
    "创建或更新幻灯片，编辑演示文稿内容和页面布局。",
  ],
];
const fmt = (n) => n.toLocaleString("en-US"),
  size = 12;
const filters = ["cat", "risk", "archive", "license", "repo", "licenseState"];
const shortcuts = document.querySelectorAll("#shortcuts button");
const licenseLabels = {
  archived: "归档许可已核验",
  standard: "标准许可线索 · 需核对适用范围",
  custom: "专门条款或局部声明 · 请查看原文",
  unknown: "许可未确认",
};
const licenseShort = {
  archived: "归档许可已核验",
  standard: "标准许可线索",
  custom: "专门条款",
  unknown: "许可未确认",
};
const stateLabels = {
  same: "版本一致",
  different: "版本不同",
  locked: "已锁定",
  unknown: "无法比较",
};
const stateHints = {
  same: "已安装提交与当前索引一致",
  different: "已安装提交与当前索引不同，不代表存在可安装的新版本",
  locked: "本地已锁定版本，切换需显式指定新的固定提交",
  unknown: "缺少索引、索引记录或安装提交，无法比较",
};
const reasonLabels = {
  missing_index: "当前缺少技能索引",
  missing_entry: "当前索引中没有该技能的记录",
  missing_revision: "安装记录缺少提交版本",
};
const filterLabels = {
  cat: ["分类", (v) => v],
  risk: [
    "审核状态",
    (v) =>
      ({
        review: "待复核",
        high: "优先复核",
        normal: "常规复核",
        unreviewed: "无静态命中",
      })[v] || v,
  ],
  archive: [
    staticCatalog ? "仓库归档" : "本地归档",
    (v) => ({ yes: "已归档", no: "仅索引" })[v] || v,
  ],
  license: ["许可线索", (v) => (v === "unknown" ? "未识别" : v)],
  repo: ["来源仓库", (v) => v],
  licenseState: ["许可依据", (v) => licenseShort[v] || v],
};
const norm = (s) => s.normalize("NFKC").trim().toLowerCase();
function emptyLocal() {
  return {
    token: null,
    installed: [],
    summary: { same: 0, different: 0, locked: 0, unknown: 0, total: 0 },
    index_available: false,
  };
}
const storedLayout = pref("layout", "grid");
let data = [],
  local = emptyLocal(),
  view = "all",
  page = 0,
  localState = "",
  layout = storedLayout === "rows" ? "rows" : "grid",
  busy = false,
  ready = false;
const storedSaved = pref("saved", []);
const saved = new Set(
  Array.isArray(storedSaved)
    ? storedSaved.filter((id) => typeof id === "string")
    : [],
);
const installed = (r) => (local.installed || []).find((x) => x.id === r.id);
const license = (r) => r.license_evidence?.candidate || r.license || "unknown";
const categoryIcons = [
  [/论文|研究|教育|知识|科学/, "orange", "book"],
  [/金融|数据/, "green", "chart"],
  [/办公|写作|内容/, "red", "file"],
  [/编程|前端|后端|开发/, "violet", "code"],
  [/自动化|测试/, "green", "window"],
  [/设计|媒体/, "blue", "photo"],
  [/人工智能|AI|Agent/, "violet", "spark"],
  [/云计算|安全|运维/, "cyan", "terminal"],
];
function glyph(el, r) {
  const featuredItem = featured[r.rank];
  const [, color, shape] = categoryIcons.find(([pattern]) =>
    pattern.test(r.primary_category),
  ) || [null, "blue", "box"];
  add(el, "span", "glyph " + (featuredItem?.[2] || color)).append(
    icon(featuredItem?.[3] || shape),
  );
}
function prepare(r) {
  r.normalName = norm(r.name);
  r.terms = (r.aliases || []).map(norm);
  r.rank = featured.findIndex(
    ([repo, name]) => repo === r.repository && name === r.name,
  );
  r.search = [
    r.id,
    r.name,
    r.repository,
    r.description,
    r.description_zh,
    r.translation_zh,
    ...r.terms,
    featured[r.rank]?.[4],
    ...r.categories,
  ]
    .join(" ")
    .normalize("NFKC")
    .toLowerCase();
  return r;
}
function localRow(meta) {
  return prepare({
    id: meta.id,
    name: meta.id,
    repository: "本机安装记录",
    source_url: "",
    source_path: "",
    commit_sha: meta.catalog || "",
    package_hash: "",
    first_seen_at: "",
    categories: [],
    primary_category: "本机",
    description: "当前索引中没有该技能的记录，无法比较版本。",
    description_zh: "当前索引中没有该技能的记录，无法比较版本。",
    translation_zh: null,
    findings: [],
    license_evidence: {},
    license: "unknown",
    license_state: "unknown",
    review_priority: "none",
    auto_indexed: false,
    documentation_score: 0,
    dependency_files: [],
    local_path: null,
    aliases: [],
    _localOnly: true,
  });
}
function syncLocalRows() {
  const manage = !staticCatalog && !!local.token;
  data = data.filter(
    (r) =>
      !r._localOnly ||
      (manage && (local.installed || []).some((meta) => meta.id === r.id)),
  );
  if (!manage) return;
  for (const meta of local.installed || [])
    if (!data.some((r) => r.id === meta.id)) data.push(localRow(meta));
}
function card(r) {
  const entry = add($("list"), "article");
  const head = add(entry, "div", "cardhead");
  glyph(head, r);
  const name = add(head, "div");
  const open = button(name, r.name, () => details(r), "open");
  open.title = r.name;
  open.setAttribute("aria-haspopup", "dialog");
  add(name, "span", "origin", r.repository).title = r.repository;
  if (!r._localOnly) {
    const save = button(
      head,
      "",
      () => {
        const had = saved.has(r.id);
        if (had) saved.delete(r.id);
        else saved.add(r.id);
        store("saved", [...saved]);
        mark();
        notify(had ? "已取消收藏" : "已加入我的收藏");
        if (view === "saved") render();
      },
      "save",
    );
    save.append(icon("bookmark"));
    const mark = () => {
      const on = saved.has(r.id);
      save.setAttribute("aria-pressed", on);
      save.title = on ? "取消收藏" : "收藏";
      save.setAttribute("aria-label", save.title + " " + r.name);
    };
    mark();
  }
  const summary = featured[r.rank]?.[4] || r.description_zh || r.description;
  add(
    entry,
    "p",
    "desc",
    (summary === r.translation_zh ? "机译 · " : "") + summary,
  );
  const foot = add(entry, "div", "cardfoot");
  const meta = installed(r);
  add(foot, "span", "tag", r._localOnly ? "本机记录" : r.primary_category);
  if (r.findings.length)
    add(foot, "span", "flag warn", r.review_priority === "high" ? "优先复核" : "待复核");
  else if (meta) {
    const flag = add(
      foot,
      "span",
      "flag state-" + meta.state,
      stateLabels[meta.state] || "无法比较",
    );
    flag.title = stateHints[meta.state] || "";
  } else if (r.local_path) add(foot, "span", "flag", "已归档");
  if (!r._localOnly) {
    const score = add(foot, "span", "score", "文档 " + r.documentation_score);
    score.title = "文档结构评分，满分 100";
    score.prepend(icon("check"));
  }
}
function jump(n) {
  page = n;
  render();
  $("workspace").scrollIntoView();
}
function nearName(a, b) {
  if (Math.abs(a.length - b.length) > 1 || a === b) return false;
  if (a.length > b.length) [a, b] = [b, a];
  let i = 0;
  while (i < a.length && a[i] === b[i]) i++;
  if (a.length !== b.length) return a.slice(i) === b.slice(i + 1);
  return a.slice(i + 1) === b.slice(i + 1) ||
    (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
}
function matchFilter(r, key, value) {
  if (!value) return true;
  switch (key) {
    case "cat": return r.categories.includes(value);
    case "risk":
      if (value === "review") return !!r.findings.length;
      if (value === "unreviewed") return !r.findings.length;
      return r.review_priority === value;
    case "archive": return (value === "yes") === !!r.local_path;
    case "license": return license(r) === value;
    case "licenseState": return r.license_state === value;
    case "repo": return r.repository === value;
  }
}
function relevance(r, query, words) {
  if (query === r.id) return 100;
  if (query === r.normalName) return 90;
  if (r.terms.includes(query)) return 80;
  return words.filter((w) => r.normalName.includes(w) || r.terms.includes(w)).length;
}
for (const chip of shortcuts) {
  chip.onclick = () => {
    const {select, value} = chip.dataset;
    $(select).value = $(select).value === value ? "" : value;
    page = 0;
    render();
  };
  add(chip, "b");
}
function renderManage() {
  const summary = local.summary || {};
  const total = (local.installed || []).length;
  const chips = [
    ["all", "全部", null],
    ["installed", "已安装", total],
    ["same", "版本一致", summary.same || 0],
    ["different", "版本不同", summary.different || 0],
    ["locked", "已锁定", summary.locked || 0],
    ["unknown", "无法比较", summary.unknown || 0],
  ];
  $("manage-total").textContent =
    "已安装 " + total + " 个技能" + (local.index_available ? "" : " · 索引不可用");
  const box = $("manage-summary");
  box.replaceChildren();
  for (const [value, label, count] of chips) {
    const key = value === "all" ? "" : value;
    const b = button(box, label, () => {
      localState = localState === key ? "" : key;
      page = 0;
      render();
    });
    if (count !== null) add(b, "b", "", fmt(count));
    b.dataset.state = value;
    b.setAttribute("aria-pressed", localState === key);
  }
  const notes = [];
  if (!local.index_available)
    notes.push("当前缺少技能索引，无法比较已安装版本。");
  if (summary.locked)
    notes.push(
      "已锁定版本不会自动切换；如需切换，请在命令行使用 --pin 指定新的固定提交。",
    );
  if (summary.different)
    notes.push(
      "版本不同仅表示已安装提交与当前索引记录不一致，不代表存在可安装的新版本；升级前请打开详情预览确认。",
    );
  if (summary.unknown && local.index_available)
    notes.push("部分安装记录缺少提交版本或当前索引中没有对应记录，无法比较。");
  $("manage-note").textContent =
    notes.join(" ") ||
    "版本比较基于已安装记录中的提交与当前索引的 commit_sha。";
}
function render() {
  if (!ready) return;
  const query = norm($("q").value),
    words = query.split(/\s+/);
  const active = filters.filter((key) => $(key).value).map((key) => [key, $(key).value]);
  const manage = !staticCatalog && !!local.token;
  const stateFilter = view === "local" && manage ? localState : "";
  const scope = data.filter((r) => {
    if (view === "all") return !r._localOnly;
    if (view === "saved") return !r._localOnly && saved.has(r.id);
    if (!manage) return !!r.local_path;
    if (!stateFilter) return !!r.local_path || !!installed(r);
    const meta = installed(r);
    return !!meta && (stateFilter === "installed" || meta.state === stateFilter);
  });
  const matches = scope.filter((r) => words.every((w) => r.search.includes(w)));
  for (const chip of shortcuts) {
    const {select, value} = chip.dataset;
    const others = active.filter(([key]) => key !== select);
    const count = matches.filter((r) => matchFilter(r, select, value) &&
      others.every(([key, v]) => matchFilter(r, key, v))).length;
    chip.querySelector("b").textContent = fmt(count);
    chip.setAttribute("aria-pressed", $(select).value === value);
  }
  const results = matches.filter((r) =>
    active.every(([key, v]) => matchFilter(r, key, v)),
  );
  const sort = $("sort").value;
  if (sort === "score")
    results.sort((a, b) => b.documentation_score - a.documentation_score);
  else if (sort === "time")
    results.sort((a, b) => b.first_seen_at.localeCompare(a.first_seen_at));
  else if (sort === "name")
    results.sort((a, b) => a.name.localeCompare(b.name));
  else if (query) {
    for (const r of results) r.relevance = relevance(r, query, words);
    results.sort((a, b) => b.relevance - a.relevance);
  }
  else if (view === "local")
    results.sort((a, b) => Number(!!installed(b)) - Number(!!installed(a)));
  $("heading").textContent = query
    ? "搜索结果"
    : {
        all: "全部技能",
        saved: "我的收藏",
        local: staticCatalog ? "已归档技能" : "本地归档",
      }[view];
  $("count").textContent = fmt(results.length) + " 条记录";
  $("count").title = "来源记录数，包含不同来源的相同技能包";
  $("clear").hidden = !query;
  $("filter").classList.toggle(
    "active",
    active.length > 0 || !$("filters").hidden,
  );
  const filterCount = $("filter-count");
  filterCount.textContent = active.length ? String(active.length) : "";
  filterCount.hidden = !active.length;
  const activeBox = $("active-filters");
  activeBox.replaceChildren();
  activeBox.hidden = !active.length;
  for (const [key, value] of active) {
    const [label, format] = filterLabels[key] || [key, (v) => v];
    const chip = button(
      activeBox,
      label + "：" + format(value) + " ×",
      () => {
        $(key).value = "";
        page = 0;
        render();
      },
      "filter-chip",
    );
    chip.title = "移除该筛选";
    chip.setAttribute("aria-label", "移除筛选 " + label + " " + format(value));
  }
  if (active.length)
    button(
      activeBox,
      "清除全部",
      () => {
        for (const key of filters) $(key).value = "";
        page = 0;
        render();
      },
      "clear-filters",
    );
  $("manage").hidden = !(view === "local" && manage);
  if (view === "local" && manage) renderManage();
  $("hint").hidden = view !== "local";
  $("hint").textContent = staticCatalog
    ? "这些技能在 GitHub 仓库中提供完整归档。在线目录仅供查阅，安装和版本管理需在自己的电脑上运行。"
    : local.token
      ? "当前目录已安装 " +
        (local.installed || []).length +
        " 个技能。打开技能详情，预览文件与目标路径后再确认操作。"
      : "当前为只读模式。如需管理本地归档，请在项目根目录运行 python skillhub.py serve --dest ./data/managed。";
  $("list").replaceChildren();
  $("list").className = layout;
  for (const key of ["grid", "rows"])
    $(key).setAttribute("aria-pressed", layout === key);
  const last = Math.max(0, Math.ceil(results.length / size) - 1);
  page = Math.min(last, page);
  results.slice(page * size, (page + 1) * size).forEach(card);
  if (!results.length) {
    const empty = add($("list"), "div", "empty");
    const first =
      view === "saved" &&
      !data.some((r) => !r._localOnly && saved.has(r.id));
    add(
      empty,
      "h3",
      "",
      first ? "点击技能右上角的书签即可收藏" : "没有找到匹配的技能",
    );
    if (/^[a-z][a-z0-9_-]{3,63}$/.test(query) && !/^[a-f0-9]{16}$/.test(query)) {
      const options = scope.filter((r) => active.every(([key, v]) => matchFilter(r, key, v)) &&
        nearName(query, r.normalName));
      for (const name of [...new Set(options.map((r) => r.name))].sort().slice(0, 3))
        button(empty, "试试 " + name, () => {
          $("q").value = name;
          page = 0;
          render();
        }, "suggestion");
    }
    button(
      empty,
      first ? "浏览技能广场" : "清除搜索与筛选",
      () => (first ? switchTo("all") : reset()),
      "btn",
    );
  }
  $("pager").hidden = !last;
  $("prev").disabled = !page;
  $("next").disabled = page === last;
  $("pages").replaceChildren();
  for (let n = 0; n <= last; n++) {
    if (n !== 0 && n !== last && Math.abs(n - page) > 1) {
      if (Math.abs(n - page) === 2) add($("pages"), "span", "", "…");
      continue;
    }
    const b = button($("pages"), n + 1, () => jump(n));
    if (n === page) b.setAttribute("aria-current", "page");
  }
}
function reset() {
  for (const key of [...filters, "sort", "q"]) $(key).value = "";
  localState = "";
  page = 0;
  render();
}
function switchTo(key) {
  view = key;
  document.querySelectorAll("[data-view]").forEach((b) => {
    if (b.dataset.view === view) {
      b.setAttribute("aria-current", "page");
      document.title = b.textContent + " · OpenSkillsHub";
    } else b.removeAttribute("aria-current");
  });
  $("filters").hidden = true;
  $("filter").setAttribute("aria-expanded", "false");
  reset();
}
for (const b of document.querySelectorAll("[data-view]"))
  b.onclick = () => switchTo(b.dataset.view);
for (const key of ["rows", "grid"])
  $(key).onclick = () => {
    layout = key;
    store("layout", key);
    render();
  };
for (const key of [...filters, "q", "sort"])
  $(key).oninput = () => {
    page = 0;
    render();
  };
$("filter").onclick = () => {
  $("filters").hidden = !$("filters").hidden;
  $("filter").setAttribute("aria-expanded", !$("filters").hidden);
  render();
};
$("reset").onclick = reset;
$("prev").onclick = () => jump(page - 1);
$("next").onclick = () => jump(page + 1);
$("clear").onclick = () => {
  $("q").value = "";
  $("q").focus();
  page = 0;
  render();
};
document.addEventListener("keydown", (e) => {
  const dialog = $("detail");
  if (dialog.open) {
    if (e.key === "Tab") {
      const focusable = [...dialog.querySelectorAll(
        'a[href], button:not(:disabled), summary, input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])',
      )].filter((el) => el.getClientRects().length > 0);
      if (!focusable.length) {
        e.preventDefault();
        dialog.focus({preventScroll: true});
        return;
      }
      const first = focusable[0], last = focusable[focusable.length - 1];
      const active = document.activeElement;
      if (e.shiftKey) {
        if (active === first || active === dialog || !dialog.contains(active)) {
          e.preventDefault();
          last.focus();
        }
      } else if (active === last || active === dialog || !dialog.contains(active)) {
        e.preventDefault();
        first.focus();
      }
    }
    return;
  }
  if (e.key === "/" && !e.ctrlKey && !e.metaKey && e.target !== $("q")) {
    e.preventDefault();
    $("q").focus();
  }
  if (e.key === "Escape" && e.target === $("q")) $("clear").click();
});
function focusDialog() {
  $("detail").focus({preventScroll: true});
}
function modal(r, caption) {
  const dialog = $("detail");
  if (!dialog.open) {
    dialogReturn =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
  }
  $("caption").textContent = caption;
  $("actions").replaceChildren();
  $("body").replaceChildren();
  dialog.setAttribute("aria-labelledby", "caption");
  const head = add($("body"), "div", "cardhead");
  glyph(head, r);
  const title = add(head, "div");
  add(title, "h2", "", r.name).id = "title";
  const link = add(
    title,
    "a",
    "",
    r._localOnly ? "本机安装记录" : r.repository + " ↗",
  );
  if (!r._localOnly && r.source_url.startsWith("https://github.com/")) {
    link.href = r.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
  }
  $("detail").setAttribute("aria-labelledby", "caption title");
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}
function fields(items) {
  const dl = add($("body"), "dl");
  for (const [key, value] of Object.entries(items)) {
    add(dl, "dt", "", key);
    add(dl, "dd", "", value || "—");
  }
}
const labels = {
  install: "安装",
  uninstall: "卸载",
  update: "升级",
  rollback: "回滚",
};
function evidenceLink(r, path, label, line, endLine) {
  const item = add($("body"), "p");
  const parts = path.split("/");
  if (
    !/^[\w.-]+\/[\w.-]+$/.test(r.repository) ||
    !/^[a-f0-9]{40}$/.test(r.commit_sha) ||
    parts.some((p) => !p || p === "." || p === "..")
  ) {
    item.textContent = label;
    return;
  }
  const link = add(item, "a", "", label + " ↗");
  link.href = `https://github.com/${r.repository}/blob/${r.commit_sha}/` +
    parts.map(encodeURIComponent).join("/") +
    (Number.isInteger(line) && line > 0 ? `#L${line}` : "");
  if (link.hash && Number.isInteger(endLine) && endLine > line)
    link.hash += `-L${endLine}`;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
}
function installedFields(meta) {
  return {
    已安装版本: meta.revision || "未知",
    当前索引版本:
      meta.catalog || (local.index_available ? "索引中无记录" : "索引不可用"),
    版本状态: stateLabels[meta.state] || "无法比较",
    本地锁: meta.pin || "未锁定",
  };
}
function installedNotice(meta) {
  if (meta.state === "same") return "已安装版本与当前索引一致。";
  if (meta.state === "different")
    return "版本不同：已安装提交与当前索引记录不一致，不代表存在可安装的新版本。升级前请预览文件与目标路径，确认后才会写入。";
  if (meta.state === "locked") {
    const same = meta.revision && meta.catalog && meta.revision === meta.catalog;
    return (
      "已锁定版本：本地锁定提交 " +
      (meta.pin || meta.revision || "未知") +
      "。" +
      (same
        ? "锁定版本与当前索引一致。"
        : "锁定版本与当前索引不同，网页不会自动切换锁定版本；如需切换，请在命令行使用 --pin 指定新的固定提交。")
    );
  }
  let text =
    "无法比较版本：" +
    (reasonLabels[meta.reason] || "缺少比较所需的信息") +
    "。";
  if (meta.pin) text += " 本地已锁定提交 " + meta.pin + "。";
  return text;
}
function details(r) {
  modal(r, "技能详情");
  const meta = installed(r);
  const brief = featured[r.rank]?.[4] || r.description_zh;
  if (brief)
    add(
      $("body"),
      "p",
      "",
      (brief === r.translation_zh ? "机器翻译 · " : "") + brief,
    );
  if (r._localOnly) {
    fields({
      "技能 ID": r.id,
      ...installedFields(meta),
      说明: "当前索引中没有该技能的记录，无法比较版本。仍可预览卸载或回滚。",
    });
  } else {
    const original = add($("body"), "details");
    add(original, "summary", "", "查看原文");
    add(original, "p", "", r.description);
    if (r.translation_zh && r.translation_zh !== brief)
      add(original, "p", "", "机器翻译 · " + r.translation_zh);
    const info = {
      "技能 ID": r.id,
      分类: r.categories.join(" · "),
      文档评分: r.documentation_score + " / 100",
      提交版本: r.commit_sha,
      许可依据: licenseLabels[r.license_state],
      许可线索: license(r) === "unknown" ? "未确认，请核对上游授权" : license(r),
      依赖声明: r.dependency_files?.join("\n") || "未识别",
      归档状态: r.local_path || "仅索引",
      收录方式: r.auto_indexed ? "自动筛选通过 · 未经人工安全审核" : "已有目录记录",
      首次收录: r.first_seen_at.slice(0, 10),
    };
    if (meta) Object.assign(info, installedFields(meta));
    fields(info);
    for (const path of r.license_evidence?.paths || [])
      evidenceLink(r, path, "许可文件 · " + path);
    const trace = r.license_trace;
    if (trace) {
      add($("body"), "p", "", `${trace.clue}。待核实：${trace.needs_confirmation}。`);
      evidenceLink(r, trace.path, "许可线索原文", trace.line_start, trace.line_end);
    }
    if (r.findings.length) {
      add(
        $("body"),
        "p",
        "warn",
        (r.review_priority === "high" ? "优先复核 · 存在非文档命中" : "常规复核 · 仅文档命中") +
        "，共 " + r.findings.length + " 项。请结合上下文判断实际行为。",
      );
      const folder = r.source_path?.replace(/[^/]+$/, "") || "";
      for (const [file, line, reason] of r.findings)
        evidenceLink(r, folder + file, file + " · 第 " + line + " 行 · " + reason, line);
    } else
      add($("body"), "p", "", "未经人工安全审核，使用前请检查原始文件和许可证。");
  }
  if (meta)
    add(
      $("body"),
      "p",
      meta.state === "different" ? "warn" : "",
      installedNotice(meta),
    );
  button($("actions"), "复制 ID", async (e) => {
    const button = e.currentTarget;
    try {
      await navigator.clipboard.writeText(r.id);
      button.textContent = "已复制";
      notify("已复制技能 ID");
    } catch {
      button.textContent = "请手动复制";
      notify("复制失败，请手动选择技能 ID");
    }
  });
  if (!staticCatalog && local.token) {
    const ops = meta ? ["update", "rollback", "uninstall"] : ["install"];
    for (const action of ops) {
      if (action === "rollback" && !meta?.history) continue;
      if (["install", "update"].includes(action) && (!r.local_path || r.findings.length))
        continue;
      button(
        $("actions"),
        labels[action] + "预览",
        () => manage(r, action),
        action === "install" ? "primary" : "",
      );
    }
  }
  focusDialog();
}
async function json(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) throw Error("请求失败 · " + res.status);
  return res.json();
}
async function refresh() {
  if (staticCatalog) {
    $("mode").textContent = "在线目录";
    return;
  }
  try {
    const status = await json("/api/manage");
    local = {
      token: status.token || null,
      installed: Array.isArray(status.installed) ? status.installed : [],
      summary: status.summary || {
        same: 0,
        different: 0,
        locked: 0,
        unknown: 0,
        total: 0,
      },
      index_available: !!status.index_available,
    };
  } catch {
    local = emptyLocal();
  }
  $("mode").textContent = local.token ? "管理模式" : "只读模式";
}
async function manage(r, action, confirm) {
  if (busy || staticCatalog) return;
  busy = true;
  const dialog = $("detail");
  $("close").disabled = true;
  dialog
    .querySelectorAll("#actions button")
    .forEach((b) => (b.disabled = true));
  try {
    const plan = await json("/api/manage", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Hub-Token": local.token,
      },
      body: JSON.stringify({ id: r.id, action, confirm }),
    });
    if (plan.error) throw Error(plan.error);
    if (!confirm) {
      if (!plan.confirm) throw Error("预览失败，请重新打开详情");
      modal(r, labels[action] + "预览");
      const meta = installed(r);
      const preview = {
        目标路径: plan.target,
        文件清单: plan.files.join("\n"),
        版本: plan.revision,
        许可证: plan.license,
        内容哈希: plan.hash,
      };
      if (action === "update" && meta) {
        preview["当前已安装版本"] = meta.revision || "未知";
        preview["版本状态"] = stateLabels[meta.state] || "无法比较";
      }
      fields(preview);
      add(
        $("body"),
        "p",
        "warn",
        action === "update" && meta?.state === "locked"
          ? "该技能已锁定版本，网页不会自动切换锁定版本。请核对文件和路径，预览在 90 秒内有效。"
          : "请核对文件和路径。技能未经安全审核，预览在 90 秒内有效。",
      );
      button($("actions"), "返回", () => details(r));
      button(
        $("actions"),
        "确认" + labels[action],
        () => manage(r, action, plan.confirm),
        action === "uninstall" ? "danger" : "primary",
      );
      focusDialog();
    } else {
      await refresh();
      syncLocalRows();
      dialog.close();
      render();
      notify(labels[action] + "完成");
    }
  } catch (error) {
    details(r);
    add($("body"), "p", "warn", error.message);
    dialog.scrollTop = dialog.scrollHeight;
    focusDialog();
  } finally {
    busy = false;
    $("close").disabled = false;
  }
}
$("detail").addEventListener("close", () => {
  const target = dialogReturn;
  dialogReturn = null;
  if (
    target &&
    target.isConnected &&
    !$("detail").contains(target) &&
    target.getClientRects().length
  )
    target.focus({preventScroll: true});
});
$("detail").oncancel = (e) => {
  if (busy) e.preventDefault();
};
$("close").onclick = () => $("detail").close();
async function init() {
  const [rowsResult] = await Promise.allSettled([
    json(staticCatalog || "/api/skills"),
    refresh(),
  ]);
  const rows = rowsResult.status === "fulfilled" ? rowsResult.value : null;
  if (!Array.isArray(rows)) {
    if (!staticCatalog && local.token) {
      data = [];
      syncLocalRows();
      ready = true;
      $("stats").textContent = "技能索引不可用，仅显示本机安装记录";
      switchTo("local");
      return;
    }
    $("stats").textContent = "无法加载技能目录";
    $("mode").textContent = "连接失败";
    button(
      add($("list"), "div", "empty"),
      "重新加载",
      () => location.reload(),
      "btn",
    );
    return;
  }
  data = rows.map(prepare);
  data.sort(
    (a, b) =>
      (a.rank < 0 ? Infinity : a.rank) - (b.rank < 0 ? Infinity : b.rank),
  );
  const cats = new Set(data.flatMap((r) => r.categories)),
    repos = new Set(data.map((r) => r.repository));
  for (const [key, values] of [
    ["cat", cats],
    ["repo", repos],
    ["license", new Set(data.map(license))],
  ]) {
    for (const v of [...values].sort((a, b) => a.localeCompare(b, "zh-CN")))
      add($(key), "option", "", v === "unknown" ? "未识别" : v).value = v;
  }
  $("stats").replaceChildren();
  for (const [value, label] of [
    [new Set(data.map((r) => r.package_hash)).size, "技能包"],
    [repos.size, "来源仓库"],
    [cats.size, "分类"],
  ]) {
    const item = add($("stats"), "span", "", label);
    const b = document.createElement("b");
    b.textContent = fmt(value);
    item.prepend(b);
  }
  syncLocalRows();
  ready = true;
  render();
}
init();
