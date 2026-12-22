#!/usr/bin/env python3
"""Build the browser index from the book indexes in a LeanRegret checkout."""
import argparse
import hashlib
import subprocess
from pathlib import Path
import json
import re

# Titles, types and short captions for OptML 1.0. The source index gives only
# numbers and declarations. The chapter is implicit for the 15 algorithms.
OPTML = [
    ("Introduction", [
        ("Lemma", "A MAX-CUT reduction for additive approximation"),
    ]),
    ("Optimization and analysis", [
        ("Theorem", "The projection inequality"),
        ("Theorem", "First-order optimality on a convex set"),
        ("Lemma", "Gradient, distance and gap under strong convexity or smoothness"),
        ("Theorem", "Gradient descent with the Polyak step size"),
        ("Lemma", "Convergence rates from a scalar recurrence"),
    ]),
    ("Stochastic gradient descent", [
        ("Lemma", "Backpropagation in a register program"),
        ("Theorem", "Stationarity for smooth gradient descent"),
        ("Lemma", "From gradient norm to objective gap"),
        ("Theorem", "Expected stationarity for stochastic gradient descent"),
    ]),
    ("Generalization and nonsmooth optimization", [
        ("Lemma", "Risk at an independent uniform iterate"),
        ("Theorem", "Online gradient descent and regret"),
        ("Theorem", "Random-sign lower bound for online regret"),
        ("Theorem", "Logarithmic regret for strongly convex losses"),
        ("Theorem", "Stochastic gradient descent for strongly convex objectives"),
    ]),
    ("Regularization", [
        ("Theorem", "Mistake lower bound for deterministic expert advice"),
        ("Theorem", "Weighted majority guarantees"),
        ("Lemma", "Deterministic weighted majority"),
        ("Lemma", "Randomized weighted majority"),
        ("Theorem", "Second-order Hedge bound"),
        ("Definition", "Bregman divergence"),
        ("Theorem", "Agile mirror descent with a local norm"),
    ]),
    ("Adaptive regularization", [
        ("Proposition", "Increment of the trace of a matrix square root"),
        ("Proposition", "Optimal trace-normalized metric"),
        ("Theorem", "Full-matrix AdaGrad"),
        ("Corollary", "Full-matrix AdaGrad and the optimal fixed metric"),
        ("Lemma", "Trace bound on regret"),
        ("Lemma", "Sum of squared adaptive dual norms"),
        ("Lemma", "Drift of the adaptive metric"),
        ("Theorem", "Diagonal AdaGrad"),
    ]),
    ("Variance reduction", [
        ("Theorem", "Linear convergence on well-conditioned objectives"),
        ("Theorem", "Projected epoch gradient descent with variance reduction"),
        ("Lemma", "Contraction over a single epoch"),
    ]),
    ("Nesterov acceleration", [
        ("Theorem", "Accelerated convergence at phase boundaries"),
        ("Lemma", "One-step distance estimate"),
        ("Lemma", "Coupling the primal and dual updates"),
    ]),
    ("Conditional gradients", [
        ("Theorem", "Frank–Wolfe convergence with clipped step sizes"),
    ]),
    ("Second-order methods", [
        ("Definition", "Self-concordant functions"),
        ("Definition", "Dikin ellipsoids"),
        ("Lemma", "Hessian comparison in a local norm"),
        ("Lemma", "Local distance to the minimizer"),
        ("Theorem", "Iteration bound for robust Newton steps"),
        ("Lemma", "Objective decrease for a damped step"),
        ("Lemma", "Preconditioned gradient descent"),
        ("Lemma", "Series for a scaled matrix inverse"),
        ("Definition", "Single-term inverse estimator"),
        ("Definition", "Recursive inverse estimator"),
    ]),
    ("Hyperparameter optimization", [
        ("Fact", "Fourier expansion on the Boolean cube"),
        ("Assumption", "Low-degree sparse approximation in mean square"),
        ("Remark", "Parity obstructs low-degree approximation"),
        ("Proposition", "Sparse recovery under a restricted-isometry hypothesis"),
        ("Remark", "Convexity of the penalized objective"),
        ("Theorem", "Harmonica for exact sparsity and noiseless labels"),
    ]),
]

ALGORITHMS = [
    (2, "Gradient descent with the Polyak step size"),
    (3, "Gradient descent"), (3, "Stochastic gradient descent"),
    (4, "Online gradient descent"), (4, "Stochastic gradient descent"),
    (5, "Hedge"), (5, "Regularized follow the leader"),
    (5, "Online mirror descent"), (6, "Full-matrix AdaGrad"),
    (6, "Diagonal AdaGrad"), (7, "Epoch gradient descent"),
    (8, "Simplified Nesterov acceleration"), (9, "Conditional gradient"),
    (10, "Robust Newton’s method"), (10, "Preconditioned gradient descent"),
]

LINK = re.compile(r'\[([^\]]+)\]\(\.\./(?:\.\./)?([\w/.]+\.lean#L[0-9]+)\)')


def proofs(line, root):
    found = []
    for name, url in LINK.findall(line):
        name = name.strip("`").replace(r"\_", "_")
        path, number = url.split("#L")
        p = (root / path).resolve()
        if not p.is_relative_to(root) or int(number) <= 0:
            raise ValueError(url)
        decl = p.read_text(encoding="utf-8").splitlines()[int(number)-1]
        match = re.match(r'(?:noncomputable )?(?:def|theorem|lemma|structure|abbrev|class|alias) (\S+)', decl)
        if not match:
            raise ValueError(f"Missing declaration at {url}")
        # A few OCO notes use descriptive labels. Check all identifier labels.
        actual = match[1]
        if ' ' not in name and not (name == actual or name.endswith("." + actual) or actual.endswith("." + name)):
            raise ValueError(f"Expected {name} at {url}, found {actual}")
        found.append([name, url])
    if not found:
        raise ValueError(line)
    return found


def rows(root, name):
    path = root / "docs" / name / "Book.md"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## Chapter "):
            yield ("chapter", int(line.split()[-1]), None)
        if title := re.match(r'^\[([^\]]+)\]\(((?:Chapter\d+|OracleRegret)\.md)\)', line):
            if not (path.parent / title[2]).is_file():
                raise ValueError(f"Missing chapter guide {title[2]}")
            yield ("title", title[1], title[2])
        if line.startswith("|") and ".lean#L" in line:
            num, links, note = [s.strip() for s in line.strip("|").split("|")]
            # Some OCO rows also link to other proofs in the description.
            yield num, proofs(links + " " + note, root), LINK.sub(r'\1', note)


CONTROL = [
    "Introduction",
    "Dynamical systems",
    "Markov decision processes",
    "Linear dynamical systems",
    "Optimal control of linear dynamical systems",
    "Regret in control",
    "Online nonstochastic control",
    "Online nonstochastic system identification",
    "Learning in unknown linear dynamical systems",
    "Kalman filtering",
    "Spectral filtering",
    "Luenberger observers",
    "Learning in nonlinear dynamical systems",
    "Policy classes for partially observed systems",
    "Online nonstochastic control with partial observation",
    "Second-order online learning with square loss",
]


def control_catalog(root):
    # Chapters 1–5 have a separate index, with an additional page column.
    chapters = [{"title": title, "items": []} for title in CONTROL]
    anchors = set()
    exercises = {}
    for filename in ("OnlineControlFoundations.md", "OnlineControl.md"):
        path = root / "docs" / filename
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("|") or ".lean#L" not in line:
                continue
            label, note, links = [s.strip() for s in line.strip("|").split("|")][-3:]
            label = label.replace("Ex. ", "Exercise ")
            note = note.replace(r"$\pi P=\pi$", "πP = π")
            if label == "Grid example":
                chapter = 13
            elif label.startswith("A."):
                chapter = len(chapters)
            else:
                chapter = int(re.search(r"\d+", label)[0])
            refs = proofs(links, root)
            if refs[0][0] in anchors:
                raise ValueError(f"Duplicate Control permalink for {label}")
            anchors.add(refs[0][0])
            if label.startswith("Exercise "):
                exercises[label] = refs
            else:
                # Joint theorem/exercise notes stay with their theorem.
                chapters[chapter-1]["items"].append([label.split(" and Exercise ")[0], note, refs])
    if any(not ch["items"] for ch in chapters) or len(anchors) != 88:
        raise ValueError("Review changed Control coverage or chapter boundaries")

    # The complete guide supersedes the exercise selections above. Keep the old
    # permalinks and any useful proofs that appear only in the selections.
    guide = (root / "docs" / "ControlSolutions.md").read_text(encoding="utf-8")
    seen = set()
    for section in re.split(r'(?m)^<a name="ex-', guide)[1:]:
        heading = re.match(r'(\d+\.\d+)"></a>\s+### \1 · ([^\n]+)', section)
        page = re.search(r'\[Written solution\]\(https://www\.ehazan\.com/control/solutions/Control-Solutions\.pdf#page=([1-9]\d*)\)', section)
        if not heading or not page:
            raise ValueError(f"Check Control solution {section[:30]}")
        number, title = heading.groups()
        chapter = int(number.split(".")[0])
        label = f"Exercise {number}"
        if label in seen or not 2 <= chapter <= 15:
            raise ValueError(label)
        seen.add(label)
        refs = proofs(section, root)
        meta = {"page": int(page[1])}
        if label in exercises:
            previous = exercises[label]
            meta["alias"] = previous[0][0]
            urls = {url for _, url in refs}
            refs.extend(pair for pair in previous if pair[1] not in urls)
        chapters[chapter-1]["items"].append([label, title, refs, meta])
    if len(seen) != 67 or not exercises.keys() <= seen:
        raise ValueError("Review changed Control exercise coverage")
    return chapters


def catalog(root):
    oco = []
    for label, links, note in rows(root, "LeanOCO"):
        if label == "chapter":
            if links != len(oco) + 1:
                raise ValueError("Unexpected OCO chapter order")
            oco.append({"title": None, "items": []})
        elif label == "title":
            oco[-1]["title"] = links
            oco[-1]["guide"] = note
        else:
            oco[-1]["items"].append([label, note, links])
    ml = [{"title": title, "items": []} for title, _ in OPTML]
    for label, links, _ in rows(root, "LeanOptML"):
        if label.startswith("Algorithm "):
            num, note = ALGORITHMS[int(label.split()[1])-1]
        else:
            num, pos = map(int, label.split("."))
            kind, note = OPTML[num-1][1][pos-1]
            label = f"{kind} {label}"
        ml[num-1]["items"].append([label, note, links])
    for book, n, count in [(oco, 14, 147), (ml, 11, 68)]:
        items = [it[0] for chapter in book for it in chapter["items"]]
        if (len(book) != n or len(items) != count or len(set(items)) != count
                or any(not ch["title"] or not ch["items"] for ch in book)):
            raise ValueError("Review changed book numbering or chapter boundaries")
    # Exercise and theorem numbers overlap. Keep separate labels and URLs.
    exercise_index = root / "docs" / "LeanOptML" / "Exercises.md"
    selected = {}
    for line in exercise_index.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or ".lean#L" not in line:
            continue
        number, note, links = [piece.strip() for piece in line.strip("|").split("|")]
        chapter, _ = map(int, number.split("."))
        selected[number] = proofs(links, root)
    solutions = root / "docs" / "OptMLSolutions"
    seen = set()
    for line in (solutions / "README.md").read_text().splitlines():
        if not line.startswith("|") or ".lean#L" not in line:
            continue
        exercise, notes = [x.strip() for x in line.strip("|").split("|", 1)]
        match = re.search(r'\[(\d+\.(?:\d+|A))\]\([^)]+#page=(\d+)\) (.+)', exercise)
        if not match:
            raise ValueError(exercise)
        number, page, title = match.groups()
        chapter = int(number.split(".")[0])
        if number in seen or not 1 <= chapter <= len(ml):
            raise ValueError(number)
        seen.add(number)
        links = proofs(notes, root)
        urls = {url for _, url in links}
        links.extend(pair for pair in selected.get(number, []) if pair[1] not in urls)
        if number.endswith(".A"):
            title = "In-text proof · " + title
        elif number == "9.4":
            title = "Numerical experiment · " + title
        ml[chapter - 1]["items"].append([f"Exercise {number}", title, links, {"page": int(page)}])
    if len(seen) != 28 or not selected.keys() <= seen:
        raise ValueError("Review changed OptML exercise coverage")
    # Keep the guide's page numbers, experiment labels and additional proof notes.
    solutions = root / "docs" / "OCOSolutions"
    seen, experiments = set(), set()
    for line in (solutions / "README.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or ".lean#L" not in line:
            continue
        exercise, status, notes = [s.strip() for s in line.strip("|").split("|", 2)]
        match = re.fullmatch(r'\[(\d+\.\d+)\]\([^)]+#page=(\d+)\) (.+)', exercise)
        if not match or status not in {"Proved", "Experiment"}:
            raise ValueError(exercise)
        number, page, title = match.groups()
        chapter = int(number.split(".")[0])
        if number in seen or not 1 <= chapter <= len(oco):
            raise ValueError(f"Check OCO exercise {number}")
        seen.add(number)
        guide = {"page": int(page)}
        if status == "Experiment":
            experiments.add(number)
            guide["experiment"] = True
            title = "Numerical experiment · " + title
        if note := re.search(r'\[Proof note\]\((\w+\.md)\)', notes):
            if not (solutions / note[1]).is_file():
                raise ValueError(note[1])
            guide["proofNote"] = note[1]
        oco[chapter - 1]["items"].append([f"Exercise {number}", title, proofs(notes, root), guide])
    if len(seen) != 79 or experiments != {"3.4", "4.4", "7.5", "10.8", "11.2"}:
        raise ValueError("Review changed OCO exercise coverage")
    return {"oco": oco, "optml": ml, "control": control_catalog(root)}


def release_pages(root, index, revision, js, data, index_only=False):
    """Pin the live index, book-page pointers and static Lean anchors together."""
    if revision == "HEAD":
        revision = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Use the full release commit SHA")
    version = re.search(r'^version = "([0-9.]+)"', (root / "lakefile.toml").read_text(), re.M)[1]

    def anchor(match):
        path, label = match.groups()
        name = "gradientDescent_bound" if label == "Gradient descent" else label.rsplit(".", 1)[-1]
        declaration = re.compile(r"^(?:noncomputable )?(?:theorem|lemma|def|alias|abbrev|structure) (?:\w+\.)*" + re.escape(name) + r"\b")
        lines = (root / path).read_text(encoding="utf-8").splitlines()
        hits = [i for i, line in enumerate(lines, 1) if declaration.search(line)]
        if len(hits) != 1:
            raise ValueError(f"Check {name} in {path}")
        return re.sub(r"#L\d+", f"#L{hits[0]}", match[0])

    assets = {p.name: p.read_bytes() for p in (index / "leanregret.css", index / "leanregret.js")}
    assets["proofs.js"] = js.encode()
    pages = [index / "index.html"]
    if not index_only:
        pages.extend(index.parent / book / "index.html" for book in ("oco", "optml", "control"))
    for path in pages:
        html = path.read_text(encoding="utf-8")
        html = re.sub(r"(?<=LeanRegret/blob/)[a-f0-9]{40}|(?<=LeanRegret/tree/)[a-f0-9]{40}", revision, html)
        if path.parent == index:
            html = re.sub(r'data-revision="[a-f0-9]{40}"', f'data-revision="{revision}"', html)
            # Link the badge to release notes. Pin the proof index to the exact commit.
            badge = (f'<a class="version" href="https://github.com/eladhazan/LeanRegret/releases/tag/v{version}" '
                     f'aria-label="LeanRegret release v{version}">v{version}</a>')
            html, count = re.subn(r'<a class="version"[^>]*>[^<]+</a>', badge, html)
            if count != 1:
                raise ValueError("Expected one LeanRegret release badge")
            html, pins = re.subn(r'rev = "v[0-9.]+"', f'rev = "v{version}"', html)
            if pins != 1:
                raise ValueError("Expected one Lake dependency pin")
            # Keep BibTeX and the human-readable citation aligned with the Lake pin.
            old_version = re.search(r'<span id="cite-version">([0-9.]+)</span>', html)[1]
            year = re.search(r'<span id="cite-year">(\d{4})</span>', html)[1]
            if version != old_version:
                year = subprocess.check_output(
                    ["git", "-C", str(root), "show", "-s", "--format=%cs", revision],
                    text=True).strip()[:4]
            html = html.replace(f'id="cite-version">{old_version}', f'id="cite-version">{version}')
            html = re.sub(r'(?<=id="cite-year">)\d{4}', year, html)
            start = html.index('<code id="leanregret-bib">')
            end = html.index('</code>', start)
            citation = re.sub(r'(?<=year = \{)\d{4}', year, html[start:end])
            citation = re.sub(r'(?<=Version )[0-9.]+|(?<=releases/tag/v)[0-9.]+', version, citation)
            html = html[:start] + citation + html[end:]
            html = re.sub(r'(?<=revision )[a-f0-9]{7}(?=</a>)', revision[:7], html)
            html = re.sub(r'/blob/[a-f0-9]{40}/([\w/]+\.lean)#L\d+"[^>]*>(?:<code>)?([\w. ]+)', anchor, html)
            for file, module in re.findall(r'/blob/[a-f0-9]{40}/(\w+)\.lean"><code>import (\w+)</code>', html):
                if file != module or not (root / f"{file}.lean").is_file():
                    raise ValueError(f"Check import {module}")
            for note in re.findall(r'/blob/[a-f0-9]{40}/([\w/]+\.(?:lean|md))"', html):
                if not (root / note).is_file():
                    raise ValueError(f"Missing file {note}")
            for filename, content in assets.items():
                digest = hashlib.sha256(content).hexdigest()[:10]
                html = re.sub(re.escape(filename) + r"\?v=[a-f0-9]+", f"{filename}?v={digest}", html)
            count = sum(len(ch["items"]) for book in data.values() for ch in book)
            html = re.sub(r'(?<=aria-live="polite">)\d+ entries', f"{count} entries", html)
        yield path, html


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="LeanRegret source checkout")
    parser.add_argument("--output", type=Path, help="defaults to LeanRegret/proofs.js in the website checkout")
    parser.add_argument("--check", action="store_true", help="fail if the site data is stale")
    parser.add_argument("--index-only", action="store_true", help="leave the book pages at their own revisions")
    parser.add_argument("--revision", nargs="?", const="HEAD",
                        help="refresh site pins and anchors from the source checkout at HEAD or a supplied commit SHA")
    args = parser.parse_args()
    data = catalog(args.root.resolve())
    text = "// Generated by scripts/build_proof_index.py\nwindow.LEANREGRET_BOOKS = "
    text += json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    dest = args.output or Path(__file__).resolve().parents[1] / "LeanRegret" / "proofs.js"
    files = [(dest, text)]
    if args.revision:
        files.extend(release_pages(args.root.resolve(), dest.parent, args.revision, text, data, args.index_only))
    for path, content in files:
        if args.check:
            if path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Run scripts/build_proof_index.py to refresh {path}")
        else:
            path.write_text(content, encoding="utf-8")
    for key, chapters in data.items():
        items = [it for ch in chapters for it in ch["items"]]
        print(key, len(chapters), "chapters,", len(items), "entries,",
              sum(len(it[2]) for it in items), "proof links")


if __name__ == "__main__":
    main()
