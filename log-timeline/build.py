#!/usr/bin/env python3
"""日記(日記/YYYY-MM-DD.md)とPhotosライブラリから, ほぼ日手帳風の静的HTMLを生成する.

使い方: python3 build.py   -> out/index.html と out/img/ を作る
"""
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
from datetime import date, datetime
from pathlib import Path

VAULT = Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/Vault"
DIARY = VAULT / "日記"
ATTACH = VAULT / "attachments"
PHOTOS = Path.home() / "Pictures/Photos Library.photoslibrary"
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
IMG = OUT / "img"

DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")
ENTRY_RE = re.compile(r"^- (\d{1,2}:\d{2})\s*(.*)$")
EMBED_RE = re.compile(r"!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")


def nfc(s):
    return unicodedata.normalize("NFC", s)


def section(lines, head, level="## "):
    """見出しheadの直下から次の同レベル以上の見出しまでを返す."""
    out, on = [], False
    for ln in lines:
        if ln.startswith(level + head) and ln.strip() == level + head:
            on = True
            continue
        if on and re.match(r"^#{1,%d} " % len(level.strip()), ln):
            break
        if on:
            out.append(ln)
    return out


def parse_health(lines):
    h = {}
    raw = []
    for ln in lines:
        ln = ln.strip().lstrip("- ").strip()
        if not ln:
            continue
        m = re.search(r"歩数\s*([\d,]+)", ln)
        if m:
            h["steps"] = int(m.group(1).replace(",", ""))
        m = re.search(r"消費\s*([\d.]+)\s*kcal", ln)
        if m:
            h["burn"] = round(float(m.group(1)))
        m = re.search(r"摂取\s*([\d.]+)\s*kcal", ln)
        if m:
            h["intake"] = round(float(m.group(1)))
        m = re.search(r"P\s*([\d.]+)g", ln)
        if m:
            h["p"] = round(float(m.group(1)))
        m = re.search(r"F\s*([\d.]+)g", ln)
        if m:
            h["f"] = round(float(m.group(1)))
        m = re.search(r"C\s*([\d.]+)g", ln)
        if m:
            h["c"] = round(float(m.group(1)))
        if not re.search(r"歩数|摂取", ln):
            raw.append(ln)
    if raw:
        h["other"] = raw
    return h


def parse_diary(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    done = "\n".join(section(lines, "やったこと", "### ")).strip()
    health = parse_health(section(lines, "health", "### "))
    entries, cur = [], None
    for ln in section(lines, "log"):
        m = ENTRY_RE.match(ln)
        if m:
            cur = {"t": m.group(1).zfill(5), "raw": m.group(2)}
            entries.append(cur)
        elif cur is not None and ln.strip():
            cur["raw"] += "\n" + ln
        elif ln.strip() == "":
            continue
    out = []
    for e in entries:
        raw = e["raw"]
        imgs = [nfc(x.strip()) for x in EMBED_RE.findall(raw)]
        text = EMBED_RE.sub("", raw)
        text = re.sub(r"%%.*?%%", "", text)
        claude = bool(re.search(r"(^|\s)#claude\b", text))
        text = re.sub(r"(^|\s)#claude\b", " ", text).strip()
        if not text and not imgs:
            continue
        out.append({"t": e["t"], "x": text, "c": claude, "i": imgs})
    out.sort(key=lambda e: e["t"])
    return {"done": done, "health": health, "log": out}


def sips_jpeg(src, dst, size):
    r = subprocess.run(
        ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "75", "-Z", str(size),
         str(src), "--out", str(dst)],
        capture_output=True,
    )
    return r.returncode == 0 and dst.exists()


def diary_image(name):
    """日記に貼られた画像を out/img にサムネイル化して相対パスを返す."""
    safe = re.sub(r"[^\w.\-]", "_", nfc(name)) + ".jpg"
    dst = IMG / ("d_" + safe)
    if dst.exists():
        return "img/" + dst.name
    src = None
    for cand in ATTACH.rglob("*"):
        if nfc(cand.name) == name:
            src = cand
            break
    if src is None:
        return None
    if sips_jpeg(src, dst, 900):
        return "img/" + dst.name
    return None


def photo_files(first, last):
    """Photosライブラリの first〜last (YYYY-MM-DD) の写真を日付ごとに返す."""
    if not (PHOTOS / "database/Photos.sqlite").exists():
        return {}
    tmp = Path(tempfile.mkdtemp())
    try:
        for ext in ("", "-shm", "-wal"):
            p = PHOTOS / ("database/Photos.sqlite" + ext)
            if p.exists():
                shutil.copy(p, tmp / p.name)
        con = sqlite3.connect(tmp / "Photos.sqlite")
        rows = con.execute(
            """select ZDIRECTORY, ZFILENAME, ZUUID,
                      datetime(ZDATECREATED+978307200,'unixepoch','+9 hours')
               from ZASSET
               where ZTRASHEDSTATE=0 and ZHIDDEN=0 and ZKIND=0
                 and ZDATECREATED >= cast(strftime('%s', ?, '-9 hours') as integer) - 978307200
               order by ZDATECREATED""",
            (first,),
        ).fetchall()
        con.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    res = {}
    for d, fn, uuid, dt in rows:
        day, tm = dt[:10], dt[11:16]
        if day > last:
            continue
        dst = IMG / f"p_{uuid}.jpg"
        if not dst.exists():
            orig = PHOTOS / "originals" / d / fn
            thumb = None
            for n in (f"{uuid}_1_201_a.jpeg", f"{uuid}_1_105_c.jpeg"):
                t = PHOTOS / "resources/derivatives" / d / n
                if t.exists():
                    thumb = t
                    break
            ok = False
            if orig.exists():
                ok = sips_jpeg(orig, dst, 900)
            if not ok and thumb is not None:
                ok = sips_jpeg(thumb, dst, 900)
            if not ok:
                continue
        res.setdefault(day, []).append({"t": tm, "src": "img/" + dst.name})
    return res


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    days = {}
    for p in sorted(DIARY.iterdir()):
        m = DATE_RE.match(nfc(p.name))
        if not m:
            continue
        days[m.group(1)] = parse_diary(p)
    if not days:
        sys.exit("日記が見つからない")
    first, last = min(days), max(days)
    for dd in days.values():
        for e in dd["log"]:
            e["i"] = [s for s in (diary_image(n) for n in e["i"]) if s]
    photos = photo_files(first, last)
    for day, ps in photos.items():
        if day not in days:
            days[day] = {"done": "", "health": {}, "log": []}
        days[day]["photos"] = ps
    # 中身のない日は落とす
    data = {}
    for k in sorted(days):
        d = days[k]
        if d["done"] or d["health"] or d["log"] or d.get("photos"):
            data[k] = d
    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    html = html.replace("__BUILT__", datetime.now().strftime("%Y-%m-%d %H:%M"))
    (OUT / "index.html").write_text(html, encoding="utf-8")
    n_e = sum(len(d["log"]) for d in data.values())
    n_p = sum(len(d.get("photos", [])) for d in data.values())
    print(f"{len(data)}日 / つぶやき{n_e}件 / Photos {n_p}枚 -> {OUT/'index.html'}")


if __name__ == "__main__":
    main()
