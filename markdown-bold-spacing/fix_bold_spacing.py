"""太字 ** が閉じ/開きと認識されない箇所にだけ半角スペースを入れる.
条件: 太字の内側の端が記号(Unicode P*)で, 外側の隣接文字が空白でも記号でもない."""
import re, sys, unicodedata
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
SKIP_DIRS = {".obsidian", ".git", "archived", "attachments"}
SKIP_FILES = set()
PAIR = re.compile(r"(?<!\*)\*\*(?![\s*])(.+?)(?<![\s*])\*\*(?!\*)")
CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")

def punct(c): return unicodedata.category(c).startswith("P")
def word(c): return not c.isspace() and not punct(c)

def fix_seg(s):
    def rep(m):
        pre = s[m.start()-1] if m.start() else ""
        post = s[m.end()] if m.end() < len(s) else ""
        inner = m.group(1)
        a = " " if pre and word(pre) and punct(inner[0]) else ""
        b = " " if post and word(post) and punct(inner[-1]) else ""
        return f"{a}**{inner}**{b}"
    return PAIR.sub(rep, s)

def fix_line(line):
    out, i = [], 0
    for m in CODE.finditer(line):
        out.append(fix_seg(line[i:m.start()])); out.append(m.group(0)); i = m.end()
    out.append(fix_seg(line[i:]))
    return "".join(out)

def fix_text(text):
    lines = text.split("\n"); res = []; fence = False
    fm = lines and lines[0] == "---"
    for n, l in enumerate(lines):
        if fm:
            res.append(l)
            if n > 0 and l == "---": fm = False
            continue
        if l.lstrip().startswith(("```", "~~~")):
            fence = not fence; res.append(l); continue
        res.append(l if fence else fix_line(l))
    return "\n".join(res)

if __name__ == "__main__":
    apply = "--apply" in sys.argv
    files = changed = 0
    for p in sorted(ROOT.rglob("*.md")):
        if SKIP_DIRS & set(p.relative_to(ROOT).parts) or p.name in SKIP_FILES: continue
        try: t = p.read_text(encoding="utf-8")
        except Exception: continue
        n = fix_text(t)
        if n == t: continue
        files += 1
        diffs = [(a, b) for a, b in zip(t.split("\n"), n.split("\n")) if a != b]
        changed += len(diffs)
        print(f"## {p.relative_to(ROOT)} ({len(diffs)})")
        if "--verbose" in sys.argv:
            for a, b in diffs[:3]: print("  -", a[:120]); print("  +", b[:120])
        if apply: p.write_text(n, encoding="utf-8")
    print(f"files={files} lines={changed} apply={apply}")
