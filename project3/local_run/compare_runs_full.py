#!/usr/bin/env python3
# =============================================================================
# CROSSFADE | INFO 579 Project 3 | compare_runs_full.py
# File-by-file comparison of two runs made with  run_local.ps1 -Log
# (each a results folder, its .zip, or a .zip that contains the results zip).
#
#   python compare_runs_full.py MINE THEIRS [--report report.txt] [--context 3]
#
#   e.g.  python compare_runs_full.py .\results\MYPC_20261213_201500.zip .\nidhi_results.zip
#
# Every file found in either run is compared. Things that are expected to differ
# between two machines are masked before comparing, in both runs alike:
#   computer name, user/folder paths, dates and clock times, durations (ms / s),
#   the results-folder stamp <COMPUTER>_<yyyyMMdd_HHmmss>, separator padding (pytest pads
#   its ==== lines to the terminal width), runs of spaces. pytest/mongosh header lines that
#   report the machine (platform, rootdir, plugins, versions) are shown, not judged.
#
#   environment.txt   sha256 lines must match (inputs); other keys shown side by side, not judged
#   test_results.txt  must match line for line (same tests, same outcome)
#   pytest_junit.xml  testcases compared by (classname, name, outcome); time/host attributes ignored
#   run_log.txt       masked text must match line for line; the designed-to-fail lines are also
#                     pulled out and compared on their own
#   anything else     masked text compare (text files) or SHA-256 (binary)
#
# Exit code: 0 = MATCH, 1 = DIFFER, 2 = could not read a run.
# Standard library only. No synthetic data: it reads only the two runs you give it.
# =============================================================================
import argparse, difflib, hashlib, os, re, shutil, sys, tempfile, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

STRICT_FILES = ("environment.txt", "test_results.txt", "pytest_junit.xml", "run_log.txt")


# ---------------------------------------------------------------- progress / output
class Out:
    def __init__(self, report):
        self.lines, self.report = [], report

    def __call__(self, msg="", color=None):
        codes = {"red": "31", "green": "32", "cyan": "36", "gray": "90", "yellow": "33"}
        print(f"\033[{codes[color]}m{msg}\033[0m" if color and sys.stdout.isatty() else msg, flush=True)
        self.lines.append(msg)

    def save(self):
        if self.report:
            Path(self.report).write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def bar(i, n, label, width=28):
    done = int(width * i / n) if n else width
    sys.stdout.write(f"\r  [{'#' * done}{'.' * (width - done)}] {i}/{n}  {label[:48]:<48}")
    sys.stdout.flush()
    if i == n:
        sys.stdout.write("\n")


# ---------------------------------------------------------------- open a run
def open_run(path, tmp_root):
    p = Path(path).resolve()
    if not p.exists():
        sys.exit(f"STOP: {path} not found")
    if p.is_file() and p.suffix.lower() == ".zip":
        dest = Path(tempfile.mkdtemp(dir=tmp_root))
        with zipfile.ZipFile(p) as z:
            z.extractall(dest)
        p = dest
    env = next(iter(sorted(p.rglob("environment.txt"))), None)
    if env is None:  # a packet that holds the results zip: open the inner zips too
        for inner in sorted(p.rglob("*.zip")):
            d = Path(tempfile.mkdtemp(dir=tmp_root))
            try:
                with zipfile.ZipFile(inner) as z:
                    z.extractall(d)
            except zipfile.BadZipFile:
                continue
            env = next(iter(sorted(d.rglob("environment.txt"))), None)
            if env:
                break
    if env is None:
        print(f"STOP: no environment.txt under {path} (was it made with run_local.ps1 -Log?)")
        sys.exit(2)
    root = env.parent
    kv = {}
    for line in read_text(env).splitlines():
        if ": " in line:
            k, v = line.split(": ", 1)
            kv[k.strip()] = v.strip()
    files = {f.relative_to(root).as_posix(): f for f in sorted(root.rglob("*")) if f.is_file()}
    return {"name": root.name, "root": root, "env": kv, "files": files}


def read_text(f):
    b = Path(f).read_bytes()
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            return b.decode(enc).replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError:
            continue
    return None


def is_text(f):
    b = Path(f).read_bytes()[:4096]
    return b"\x00" not in b or b[:2] in (b"\xff\xfe", b"\xfe\xff")


# ---------------------------------------------------------------- masking
def masker(run):
    comp = run["env"].get("computer", "") or run["name"].split("_")[0]
    subs = []
    if comp:
        subs.append((re.compile(re.escape(comp), re.I), "<COMPUTER>"))
    subs += [
        (re.compile(r"<COMPUTER>_\d{8}_\d{6}"), "<RUN>"),
        (re.compile(r"\b\d{8}_\d{6}\b"), "<STAMP>"),
        (re.compile(r"[A-Za-z]:\\[^\s\"'|<>]*"), "<PATH>"),                     # Windows paths
        (re.compile(r"(?<![\w.])/(?:Users|home|tmp|var)/[^\s\"'|<>]*"), "<PATH>"),  # posix paths
        (re.compile(r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?"), "<DATETIME>"),
        (re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b"), "<DATE>"),
        (re.compile(r"\b\d{1,2}:\d{2}:\d{2}(\.\d+)?(\s?[AP]M)?\b"), "<TIME>"),
        (re.compile(r"\b\d+(\.\d+)?\s?(ms|msec|s|sec|secs|seconds)\b"), "<DUR>"),
        (re.compile(r"\(\d+:\d{2}:\d{2}\)"), "(<DUR>)"),
    ]

    sep = re.compile(r"([=\-_#*])\1{2,}")   # pytest pads "==== 150 passed in 9.8s ====" to the terminal width
    def m(text):
        for rx, rep in subs:
            text = rx.sub(rep, text)
        text = sep.sub(r"\1\1\1", text)
        return re.sub(r"[ \t]{2,}", " ", text).strip()
    return m


# ---------------------------------------------------------------- comparers
def show_diff(out, a, b, ctx, limit=40):
    d = list(difflib.unified_diff(a, b, "mine", "theirs", n=ctx, lineterm=""))
    for line in d[:limit]:
        out("        " + line, "red" if line.startswith(("-", "+")) and not line.startswith(("---", "+++")) else "gray")
    if len(d) > limit:
        out(f"        ... {len(d) - limit} more diff lines (see --report)", "gray")


def cmp_env(out, A, B):
    keys = sorted(set(A["env"]) | set(B["env"]))
    sha = [k for k in keys if k.lower().startswith("sha256")]
    bad = 0
    for k in sha:
        same = A["env"].get(k) == B["env"].get(k)
        bad += not same
        out(f"        {'same' if same else 'DIFF'}  {k}", None if same else "red")
    if not sha:
        out("        (no sha256 lines found)", "yellow")
    out("        context, shown not judged:", "gray")
    for k in keys:
        if k in sha:
            continue
        a, b = A["env"].get(k, "-"), B["env"].get(k, "-")
        out(f"          {k:<18} {a[:40]:<40} | {b[:40]}", "gray")
    return bad == 0, f"{len(sha)} input hashes, {bad} differ"


def cmp_junit(out, fa, fb):
    def cases(f):
        r = {}
        for tc in ET.parse(f).getroot().iter("testcase"):
            outcome = "passed"
            for tag in ("failure", "error", "skipped"):
                if tc.find(tag) is not None:
                    outcome = tag
            r[(tc.get("classname", ""), tc.get("name", ""))] = outcome
        return r
    a, b = cases(fa), cases(fb)
    only_a = sorted(set(a) - set(b)); only_b = sorted(set(b) - set(a))
    changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    for k in only_a: out(f"        only mine:   {k[0]}::{k[1]}", "red")
    for k in only_b: out(f"        only theirs: {k[0]}::{k[1]}", "red")
    for k in changed: out(f"        outcome:     {k[0]}::{k[1]}  {a[k]} vs {b[k]}", "red")
    ok = not (only_a or only_b or changed)
    return ok, f"{len(a)} vs {len(b)} testcases" + ("" if ok else f", {len(only_a)+len(only_b)} missing, {len(changed)} changed")


# lines that describe the machine, not the result: shown side by side, not judged
CONTEXT_LINE = re.compile(r"^\s*(platform |rootdir:|configfile:|plugins:|cachedir:|Using MongoDB:|Using Mongosh:|Current Mongosh Log ID:|mongosh \d|python \d|pytest \d)", re.I)


def cmp_text(out, fa, fb, ma, mb, ctx):
    ta, tb = read_text(fa), read_text(fb)
    if ta is None or tb is None:
        return cmp_bytes(fa, fb)
    la = [ma(l).rstrip() for l in ta.split("\n")]
    lb = [mb(l).rstrip() for l in tb.split("\n")]
    ca = [l for l in la if CONTEXT_LINE.match(l)]; cb = [l for l in lb if CONTEXT_LINE.match(l)]
    if ca != cb:
        out("        context lines (machine/versions), shown not judged:", "gray")
        for x, y in zip(ca + [""] * (len(cb) - len(ca)), cb + [""] * (len(ca) - len(cb))):
            if x != y:
                out(f"          mine:   {x}", "gray"); out(f"          theirs: {y}", "gray")
    la = [l for l in la if not CONTEXT_LINE.match(l)]
    lb = [l for l in lb if not CONTEXT_LINE.match(l)]
    while la and not la[-1]: la.pop()
    while lb and not lb[-1]: lb.pop()
    if la == lb:
        return True, f"{len(la)} lines identical after masking"
    n = sum(1 for t in difflib.ndiff(la, lb) if t[:1] in "+-")
    show_diff(out, la, lb, ctx)
    return False, f"{n} differing lines after masking"


def cmp_bytes(fa, fb):
    ha = hashlib.sha256(Path(fa).read_bytes()).hexdigest()
    hb = hashlib.sha256(Path(fb).read_bytes()).hexdigest()
    return ha == hb, f"sha256 {ha[:12]} vs {hb[:12]}"


def failure_lines(f, m):
    t = read_text(f) or ""
    keep = [l for l in t.split("\n") if "designed to fail" in l.lower() or l.startswith("(error code)")]
    return [m(l).rstrip() for l in keep]


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="File-by-file comparison of two run_local.ps1 -Log runs.")
    ap.add_argument("mine"); ap.add_argument("theirs")
    ap.add_argument("--report", default="compare_report.txt", help="write the full output here (default compare_report.txt)")
    ap.add_argument("--context", type=int, default=2, help="diff context lines (default 2)")
    args = ap.parse_args()
    out = Out(args.report)
    tmp = tempfile.mkdtemp(prefix="p3_cmpfull_")
    try:
        out("compare_runs_full.py | opening runs ...", "cyan")
        A = open_run(args.mine, tmp); B = open_run(args.theirs, tmp)
        out(f"  mine:   {A['name']}  ({len(A['files'])} files)")
        out(f"  theirs: {B['name']}  ({len(B['files'])} files)")
        ma, mb = masker(A), masker(B)
        names = sorted(set(A["files"]) | set(B["files"]),
                       key=lambda n: (Path(n).name not in STRICT_FILES, STRICT_FILES.index(Path(n).name) if Path(n).name in STRICT_FILES else 0, n))
        results = []
        out("")
        out(f"[1/2] comparing {len(names)} files", "cyan")
        for i, n in enumerate(names, 1):
            bar(i - 1, len(names), n)
            fa, fb = A["files"].get(n), B["files"].get(n)
            sys.stdout.write("\r" + " " * 90 + "\r")
            out(f"  {n}", "cyan")
            if fa is None or fb is None:
                ok, note = False, "only in " + ("theirs" if fa is None else "mine")
                out(f"        {note}", "red")
            elif Path(n).name == "environment.txt":
                ok, note = cmp_env(out, A, B)
            elif Path(n).name == "pytest_junit.xml":
                ok, note = cmp_junit(out, fa, fb)
            elif is_text(fa) and is_text(fb):
                ok, note = cmp_text(out, fa, fb, ma, mb, args.context)
            else:
                ok, note = cmp_bytes(fa, fb)
            out(f"        -> {'MATCH' if ok else 'DIFF '}  {note}", "green" if ok else "red")
            results.append((n, ok, note))
            if Path(n).name == "run_log.txt" and fa and fb:
                xa, xb = failure_lines(fa, ma), failure_lines(fb, mb)
                ok2 = xa == xb
                out(f"  {n}  [designed-to-fail lines only]", "cyan")
                for l in xa:
                    out(f"        {l}", "gray")
                if not ok2:
                    show_diff(out, xa, xb, 0)
                out(f"        -> {'MATCH' if ok2 else 'DIFF '}  {len(xa)} vs {len(xb)} lines", "green" if ok2 else "red")
                results.append((n + " [designed-to-fail]", ok2, f"{len(xa)} vs {len(xb)} lines"))
        bar(len(names), len(names), "done")

        out("")
        out("[2/2] summary", "cyan")
        for n, ok, note in results:
            out(f"  {'MATCH' if ok else 'DIFF '}  {n:<46} {note}", "green" if ok else "red")
        bad = sum(1 for _, ok, _ in results if not ok)
        out("")
        if bad == 0:
            out(f"VERDICT: MATCH  ({len(results)} checks, every file the same after masking machine/time details)", "green")
        else:
            out(f"VERDICT: DIFFER  ({bad} of {len(results)} checks disagree; red lines above)", "red")
        out(f"report written to {Path(args.report).resolve()}", "gray")
        out.save()
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
