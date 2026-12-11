"""noteの公開APIから未取り込みの記事をmd化する。出力先は引数で指定する。"""
import json, os, re, sys, urllib.request, urllib.parse
from markdownify import markdownify as md
from bs4 import BeautifulSoup

OUT = sys.argv[1]
KEYS = sys.argv[2:]
os.makedirs(f"{OUT}/assets", exist_ok=True)

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})).read()

for key in KEYS:
    d = json.loads(get(f"https://note.com/api/v3/notes/{key}"))["data"]
    title, date = d["name"], d["publish_at"][:10]
    soup = BeautifulSoup(d["body"], "html.parser")
    for fig in soup.find_all("figure"):
        img = fig.find("img")
        if img and img.get("src"):
            src = img["src"].split("?")[0]
            fn = f"{key}_{os.path.basename(urllib.parse.urlparse(src).path)}"
            path = f"{OUT}/assets/{fn}"
            if not os.path.exists(path):
                open(path, "wb").write(get(src))
            img["src"] = f"assets/{fn}"
            img["alt"] = ""
        elif fig.get("data-src"):
            a = soup.new_tag("a", href=fig["data-src"]); a.string = fig["data-src"]
            fig.replace_with(a)
    body = md(str(soup), heading_style="ATX", bullets="-").strip()
    body = re.sub(r"\n{3,}", "\n\n", body)
    safe = title.replace("/", "／").replace(" ", "+")
    fn = f"{OUT}/{date}-{safe}.md"
    open(fn, "w").write(f'---\ntitle: "{title}"\ndate: "{date}"\n---\n\n{body}\n')
    print(fn, len(body))
