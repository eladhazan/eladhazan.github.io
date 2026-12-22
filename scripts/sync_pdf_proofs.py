#!/usr/bin/env python3
"""Prepare the six book and solution PDFs for the next build.

Keep full Git clones of LeanRegret and the six source repos in one directory.
Fetch LeanRegret's tags, then run from the website repository, for example

    python3 scripts/sync_pdf_proofs.py /path/to/checkouts v1.4.0

The dry run checks the original declarations and previews changes. Repeat
with --write to update the TeX sources locally. Review the diff, rebuild the
PDFs and check the rendered links before publishing. The script edits
only local TeX sources. Requires Python 3.10+.
"""
import argparse
from functools import cache
from pathlib import Path
import re
import subprocess

FILES = (
    "OCOBook/v3links.tex", "OCOBook/v3front.tex", "OptMLBook/leanlinks.tex",
    "OnlineControlBook/lean-links.tex", "OCOSolutions/OCO-Solutions.tex",
    "OptMLSolutions/OptML-Solutions.tex", "ControlSolutions/Control-Solutions.tex",
)
TAG = r"v\d+\.\d+\.\d+"
PIN = re.compile(r"(github\.com/eladhazan/LeanRegret/(?:blob|tree)/|\\LeanRevision\}\{)"
                 rf"([0-9a-f]{{40}}|{TAG})(?=[/}}])")
LINK = re.compile(r"([\w./-]+\.lean)\\#L(\d+)(?:-L(\d+))?")
DECL = re.compile(r"^\s*(?:@\[[^\]]+\]\s*)*(?:(?:private|public|noncomputable|protected)\s+)*"
                  r"(?:theorem|lemma|abbrev|def|alias|structure|inductive|class)\s+([^\s:({\[]+)")


@cache
def read(repo, ref, path):
    revision = "refs/tags/" + ref if ref.startswith("v") else ref
    return subprocess.check_output(
        ["git", "-C", repo, "show", f"{revision}:{path}"], encoding="utf-8"
    ).splitlines()


def relocate(repo, old, tag, path, first, last):
    before = read(repo, old, path)
    after = read(repo, tag, path)
    start = int(first) - 1
    stop = int(last or first)
    if not 0 <= start < stop <= len(before) or not (decl := DECL.match(before[start])):
        raise ValueError(f"Invalid original declaration at {old}/{path}#L{first}")
    name = decl[1]
    hits = [i for i, line in enumerate(after) if (m := DECL.match(line)) and m[1] == name]
    if len(hits) != 1 or sum(m[1] == name for m in map(DECL.match, before) if m) != 1:
        raise ValueError(f"Missing or ambiguous {name} in {path}, comparing {old} to {tag}")
    offset = hits[0] - start
    anchor = f"L{hits[0] + 1}"
    if last:
        # One published range qualified an existing helper with its namespace.
        source = before[start:stop]
        target = after[hits[0]:stop + offset]
        if source != [s.replace("LeanOptimization.Adaptive.div_sqrt_eq_sqrt",
                                "div_sqrt_eq_sqrt") for s in target] and source != target:
            raise ValueError(f"Review changed range in {path}#L{first}-L{last}")
        anchor += f"-L{stop + offset}"
    return anchor


def update(repo, tag, filename, text):
    pins = {p[2] for p in PIN.finditer(text)}
    if not pins:
        raise ValueError(f"Missing source revision in {filename}")
    for doc in set(re.findall(r"docs/[\w./-]+\.md", text)):
        read(repo, tag, doc)
    for link in re.finditer(r"LeanRegret/blob/([\w.-]+)/(docs/[\w./-]+\.md)\\#ex-#1", text):
        def exercises(ref):
            return set(re.findall(r'(?:name|id)="(ex-[^"]+)"', "\n".join(read(repo, ref, link[2]))))
        original = exercises(link[1])
        if not original or not original <= exercises(tag):
            raise ValueError(f"Review exercise links in {link[2]}")
    moved = 0

    def remap(match):
        nonlocal moved
        path, first, last = match.groups()
        # OptML solutions can have an index pin and a different inline proof pin.
        inline = PIN.search(path)
        if inline:
            old = inline[2]
            path = path[inline.end() + 1:]
        elif len(pins) == 1:
            old, = pins
        else:
            raise ValueError(f"Ambiguous source revision for {path}")
        if filename.startswith("OCOSolutions/"):
            line = text[text.rfind("\n", 0, match.start()) + 1:match.start()]
            prefix = re.search(r"\\proofat\[([\w/]+)\]", line)
            folder = prefix[1] if prefix else ("LeanOCO" if r"\lean{" in line else "OCOSolutions")
            path = f"{folder}/{path}"
        anchor = relocate(repo, old, tag, path, first, last)
        result = match[1] + r"\#" + anchor
        moved += result != match[0]
        return result

    links, count = LINK.subn(remap, text)
    if count != text.count(r".lean\#L"):
        raise ValueError(f"Unrecognized proof links in {filename}")
    print(f"{filename}: {count} anchors, {moved} moved, {', '.join(sorted(pins))} -> {tag}")
    result = PIN.sub(lambda m: m[1] + tag, links)
    refs = re.findall(r"LeanRegret/(?:blob|tree)/([^/}]+)", result)
    if not set(refs) <= {tag, r"\LeanRevision"}:
        raise ValueError(f"Unsupported source revision in {filename}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", type=Path)
    parser.add_argument("tag")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    repo = args.root / "LeanRegret"
    version = f'version = "{args.tag[1:]}"'
    if not re.fullmatch(TAG, args.tag) or version not in read(repo, args.tag, "lakefile.toml"):
        parser.error("Choose a LeanRegret release tag matching its Lake package version.")
    pending = {}
    for name in FILES:
        path = args.root / name
        old = path.read_bytes().decode()
        new = update(repo, args.tag, name, old)
        if old != new:
            pending[path] = new.encode()
    # Resolve all six publications successfully before touching any source.
    if args.write:
        for path, data in pending.items():
            path.write_bytes(data)
    print(f"{len(pending)} files {'changed' if args.write else 'would change (dry run)'}.")


if __name__ == "__main__":
    main()
