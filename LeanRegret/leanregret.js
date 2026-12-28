(() => {
  "use strict";
  const byId = (id) => document.getElementById(id);
  const source = "https://github.com/eladhazan/LeanRegret/blob/" + document.body.dataset.revision + "/";
  const solutions = {
    oco: "/oco/solutions/OCO-Solutions.pdf",
    optml: "/optml/solutions/OptML-Solutions.pdf",
    control: "/control/solutions/Control-Solutions.pdf"
  };

  // The plot and the readout come from the same gradient-descent iterates.
  function svg(parent, tag, attributes, text = "") {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    node.textContent = text;
    parent.append(node);
  }

  for (let rx = 12; rx < 271; rx += 14) {
    svg(byId("contours"), "ellipse", {
      rx, ry: rx / Math.sqrt(6), fill: "none", stroke: "#10655c",
      "stroke-width": 1.3, opacity: 0.91 - 0.00255 * rx,
    });
  }
  const angle = Math.PI * 17 / 180;
  const c = 62 * Math.cos(angle), s = 62 * Math.sin(angle);
  const points = Array.from({ length: Number(byId("step").max) + 1 }, (_, t) => {
    const u = -3 * (1 - 0.29) ** t, v = -1 * (1 - 6 * 0.29) ** t;
    return { x: 270 + c*u - s*v, y: 153 - s*u - c*v, f: (u*u + 6*v*v) / 2 };
  });
  function draw() {
    const t = Number(byId("step").value);
    const path = byId("path");
    const visible = points.slice(0, t + 1);
    const line = visible.map(({x, y}) => x + "," + y).join(" ");
    path.replaceChildren();
    const ink = "#ae4121", paper = "#f9f8f3";
    for (const [stroke, width] of [[paper, 6], [ink, 3.2]]) {
      svg(path, "polyline", {points: line, fill: "none", stroke,
        "stroke-linejoin": "round", "stroke-width": width});
    }
    visible.forEach(({x, y}, i) => {
      svg(path, "circle", {cx: x, cy: y, r: i === 0 || i === t ? 6.5 : 4.5,
        fill: i ? ink : paper, stroke: i ? paper : ink, "stroke-width": i ? 2 : 3});
    });
    svg(path, "circle", {cx: 270, cy: 153, r: 4.5, fill: "#133331", stroke: paper, "stroke-width": 1.5});
    svg(path, "text", {x: points[0].x - 29, y: points[0].y + 12}, "x₀");
    svg(path, "text", {x: 282, y: 158}, "x*");
    byId("counter").value = t;
    byId("gap").value = "f = " + points[t].f.toFixed(4);
  }
  byId("step").addEventListener("input", draw);
  draw();

  for (const button of document.querySelectorAll("[data-copy]")) {
    const code = byId(button.dataset.copy);
    const label = button.textContent;
    let reset;
    button.hidden = false;
    button.setAttribute("aria-live", "polite");
    button.addEventListener("click", async () => {
      clearTimeout(reset);
      try {
        await navigator.clipboard.writeText(code.textContent);
        button.textContent = "Copied";
      } catch {
        window.getSelection().selectAllChildren(code);
        button.textContent = "Text selected · copy manually";
      }
      reset = setTimeout(() => { button.textContent = label; }, 2300);
    });
  }

  const data = window.LEANREGRET_BOOKS;
  if (!data) return;
  const search = byId("search");
  const expand = byId("expand");
  if (window.innerWidth >= 390 && (window.innerWidth <= 745 || window.innerWidth >= 1000)) search.placeholder = "Search by topic, number or Lean name";
  const normalize = (text) => text.toLowerCase().normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "").replace(/[\s–—-]+/g, " ").trim();
  // Index alternate names once, so aliases also work with chapter and book filters.
  const aliases = [
    ["rftl", "ftrl", "regularized follow the leader", "follow the regularized leader"],
    ["hedge", "mw", "mwu", "multiplicative weights", "multiplicative weights update"],
    ["ons", "online newton", "online newton step"],
    ["ogd", "online gradient descent"],
    ["pgd", "projected gradient descent"],
    ["sgd", "stochastic gradient descent"],
    ["ftpl", "follow the perturbed leader", "perturbed leader"]
  ];
  const wholeWords = new Set([
    ...aliases.flat().filter(name => !name.includes(" ")),
    "ftl", "omd", "gd", "eg", "mdp", "gpc", "grc", "lqg", "lp", "pac", "oco"
  ]);
  function searchIndex(raw) {
    // Preserve full Lean names while splitting IsONSRun, portfolio_ONS and rftlRun.
    const split = raw.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/([A-Z])([A-Z][a-z])/g, "$1 $2");
    let words = " " + normalize(split).replace(/[^a-z0-9]+/g, " ") + " ";
    for (const group of aliases) {
      if (group.some(name => words.includes(" " + name + " "))) words += group.join(" ") + " ";
    }
    return {text: normalize(raw) + words, words};
  }
  const node = (tag, text = "", className = "") => {
    const el = document.createElement(tag);
    el.className = className;
    el.textContent = text;
    return el;
  };
  const link = (name, href, cls) => {
    const a = node("a", name, cls);
    a.href = href;
    return a;
  };

  // Reuse the cross-book mapping in the table for related results and searches.
  const shared = new Map();
  const controlDeclarations = new Map();
  document.querySelectorAll(".library tbody tr").forEach(row => {
    const proof = row.querySelector("td:last-child a");
    for (const book of row.querySelectorAll('a[href^="#"]')) {
      shared.set(book.hash.slice(1), {proof, method: row.querySelector("th").firstChild.textContent});
    }
  });
  function renderEntry(key, chapter, [label, note, links, guide]) {
    const entry = node("article", "", "entry");
    const type = label.startsWith("Exercise ") ? "ex" :
      label.startsWith("Algorithm ") ? "a" :
      label.startsWith("Remark 3 after") ? "r" : "t";
    const number = label.match(/(?:\d+|A(?=\.))(?:\.(?:\d+|A))*/)?.[0] || "";
    // Some control results share a section number. Use the first declaration as the permalink.
    entry.id = key + "-" + (key === "control" && type !== "ex" ? links[0][0] : type + number);
    // Older editions sometimes list a different declaration first for the same result.
    if (key === "control" && type !== "ex") {
      for (const [name] of links) controlDeclarations.set("control-" + name, entry);
    }
    if (guide?.alias) {
      const alias = node("span");
      alias.id = key + "-" + guide.alias;
      entry.append(alias);
    }
    const title = link(label, "#" + entry.id, "entry-title");
    title.title = "Permalink to " + label;
    entry.append(title, node("p", note));
    if (guide) {
      entry.append(link("Solution (PDF)", solutions[key] + "#page=" + guide.page, "src shared ext"));
      if (key === "control") {
        entry.append(link("Proof guide", source + "docs/ControlSolutions.md#ex-" + number, "src shared ext"));
      }
      if (guide.proofNote) {
        entry.append(link("Proof note", source + "docs/OCOSolutions/" + guide.proofNote, "src shared ext"));
      }
    }
    links.forEach(([name, url]) => entry.append(link(name, source + url, "src ext")));
    const related = shared.get(entry.id);
    if (related) {
      entry.append(link("Shared proof", related.proof.href, "src shared ext"));
    }
    const terms = [key, chapter, label, note, ...links.map(pair => pair[0]),
      related?.method, related?.proof.textContent];
    return {entry, number, ...searchIndex(terms.join(" "))};
  }

  // Absolute PDF page numbers include front matter.
  const editions = {
    control: {url: "/control/Online-Control-v1.3.pdf", pages: [19, 31, 43, 59, 69, 81, 89, 99, 109, 123, 133, 147, 159, 173, 183, 191]},
    oco: {url: "https://arxiv.org/pdf/1909.05207v4", pages: [25, 41, 65, 77, 93, 123, 143, 159, 171, 189, 205, 215, 227, 239]},
    optml: {url: "/optml/OptML-v1.0.pdf", pages: [11, 19, 31, 39, 51, 67, 77, 83, 87, 97, 107]}
  };
  const chapters = [];
  for (const [key, list] of Object.entries(data)) {
    const book = document.querySelector('[data-book="' + key + '"]');
    list.forEach(({title, items, guide}, i) => {
      const n = key === "control" && i === 15 ? "A" : i + 1;
      const nn = typeof n === "number" ? String(n).padStart(2, "0") : n;
      const details = node("details");
      details.id = key + "-chapter-" + n;
      const summary = node("summary"), count = node("small");
      summary.append(node("b", nn), node("strong", title), count);
      const links = node("div", "", "chapter-links");
      const edition = editions[key];
      if (edition) links.append(link("Read chapter", edition.url + "#page=" + edition.pages[i], "ext"));
      links.append(link("Chapter link", "#" + details.id));
      if (key === "control") {
        const notes = i < 5 ? "OnlineControlFoundations.md" : "OnlineControl.md";
        links.append(link("Proofs and scope", source + "docs/" + notes, "ext"));
      } else links.append(key === "oco"
        ? link("Chapter guide", source + "docs/LeanOCO/" + guide, "ext")
        : link("Reading the statements", source + "docs/LeanOptML/Book.md#reading-the-statements", "ext"));
      const entries = items.map(item => renderEntry(key, title, item));
      details.append(summary, links, ...entries.map(row => row.entry));
      book.querySelector(".items").append(details);
      chapters.push({key, n, book, details, count, entries});
      details.addEventListener("toggle", updateExpand);
    });
  }

  let filter = "proofs";
  const shown = () => chapters.filter(ch => !ch.details.hidden);
  function updateExpand() {
    expand.textContent = shown().every(ch => ch.details.open) ? "Collapse all" : "Expand all";
  }
  expand.addEventListener("click", () => {
    const open = shown().some(ch => !ch.details.open);
    shown().forEach(ch => { ch.details.open = open; });
    updateExpand();
  });

  function render(target = null) {
    const query = normalize(search.value);
    const chapter = query.match(/\bch(?:apter)?\.?\s*(\d+)\b/);
    const terms = query.replace(chapter?.[0] ?? "", "").split(/\s+/).filter(Boolean);
    let matches = 0;
    const books = new Set();
    for (const {key, n, book, details, count, entries} of chapters) {
      let hits = 0;
      const inBook = (filter === "proofs" || filter === key) && (!chapter || n === Number(chapter[1]));
      entries.forEach(({entry, number, text, words}) => {
        entry.hidden = !inBook || !terms.every(term => {
          if (/^\d+(?:\.\d+)*$/.test(term)) return number === term;
          if (wholeWords.has(term)) return words.includes(" " + term + " ");
          return text.includes(term);
        });
        if (!entry.hidden) hits++;
      });
      details.hidden = hits === 0;
      details.open = hits > 0 && (Boolean(query) || (target && details.contains(target)));
      count.textContent = hits;
      count.setAttribute("aria-label", hits + (hits === 1 ? " entry" : " entries"));
      matches += hits;
      if (hits) books.add(book);
    }
    document.querySelectorAll("[data-book]").forEach(book => { book.hidden = !books.has(book); });
    document.querySelector(".books").classList.toggle("single", books.size === 1);
    const visible = shown(), appendix = visible.some(ch => ch.n === "A");
    const n = visible.length - Number(appendix);
    byId("matches").value = matches + (matches === 1 ? " entry" : " entries") +
      (n ? " across " + n + (n === 1 ? " chapter" : " chapters") : "") +
      (appendix ? (n ? " and Appendix A" : " in Appendix A") : "");
    byId("empty").hidden = matches > 0;
    expand.hidden = matches === 0;
    updateExpand();
    byId("filters").querySelectorAll("a").forEach(tab => {
      if (tab.hash === "#" + filter) tab.setAttribute("aria-current", "true");
      else tab.removeAttribute("aria-current");
    });
  }

  // Keep textbook, chapter and result URLs shareable, including on a fresh load.
  function route() {
    const id = location.hash.slice(1);
    const key = id.split("-")[0];
    const anchor = byId(id) || controlDeclarations.get(id);
    const target = anchor?.closest(".entry") || anchor;
    filter = Object.keys(data).includes(key) ? key : "proofs";
    search.value = filter !== "proofs" && id === filter + "-exercises" ? "Exercise" : "";
    render(target);
    if (id) (target || byId("proofs")).scrollIntoView();
  }
  window.addEventListener("hashchange", route);
  byId("filters").addEventListener("click", event => {
    const tab = event.target.closest("a");
    if (!tab || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    filter = tab.hash.slice(1);
    if (location.hash !== tab.hash) history.pushState(null, "", tab.hash);
    render();
  });
  byId("reset").addEventListener("click", () => {
    search.value = "";
    byId("filters").querySelector("a").click();
    search.focus();
  });
  search.addEventListener("input", () => {
    if (location.hash !== "#" + filter) history.replaceState(null, "", "#" + filter);
    render();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "/" && event.target !== search && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      search.focus();
      search.select();
    }
  });
  route();
})();
