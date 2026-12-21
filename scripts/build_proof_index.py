#!/usr/bin/env python3
"""Build the browser index from the book indexes in a LeanRegret checkout."""
import argparse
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

LINK = re.compile(r'\[([^\]]+)\]\(\.\./\.\./([\w/.]+\.lean#L[0-9]+)\)')


def proofs(line, root):
    found = []
    for name, url in LINK.findall(line):
        name = name.strip("`").replace(r"\_", "_")
        path, number = url.split("#L")
        p = (root / path).resolve()
        if not p.is_relative_to(root) or int(number) <= 0:
            raise ValueError(url)
        decl = p.read_text(encoding="utf-8").splitlines()[int(number)-1]
        if not re.search(r'\b(?:def|theorem|lemma|structure|abbrev|class|alias) ', decl):
            raise ValueError(f"Missing declaration at {url}")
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
    return {"oco": oco, "optml": ml}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, help="defaults to docs/proofs.js")
    parser.add_argument("--check", action="store_true", help="fail if the site data is stale")
    args = parser.parse_args()
    data = catalog(args.root.resolve())
    text = "// Generated by scripts/build_proof_index.py\nwindow.LEANREGRET_BOOKS = "
    text += json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    dest = args.output or args.root / "docs" / "proofs.js"
    if args.check:
        if dest.read_text(encoding="utf-8") != text:
            raise SystemExit(f"Run scripts/build_proof_index.py to refresh {dest}")
    else:
        dest.write_text(text, encoding="utf-8")
    for key, chapters in data.items():
        items = [it for ch in chapters for it in ch["items"]]
        print(key, len(chapters), "chapters,", len(items), "entries,",
              sum(len(it[2]) for it in items), "proof links")


if __name__ == "__main__":
    main()
