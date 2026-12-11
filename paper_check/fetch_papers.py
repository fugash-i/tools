#!/usr/bin/env python3
"""
PubMed → Gemini → Obsidian 週次論文ダイジェスト

必要な環境変数:
  GEMINI_API_KEY : Google AI Studio の API キー

実行例:
  python fetch_papers.py                                           # 当週（月〜日）
  python fetch_papers.py --start-date 2024-04-01 --end-date 2024-04-07
  python fetch_papers.py --dry-run
"""

import os
import json
import time
import argparse
import datetime
import requests
from pathlib import Path
from xml.etree import ElementTree as ET

# ── 設定 ──────────────────────────────────────────────────────────────────────

TARGET_JOURNALS = [
    "Cell", "Cell Rep", "Mol Cell", "Cancer Cell", "Cell Host Microbe",
    "Nature", "Nat Cell Biol", "Nat Commun", "Sci Rep", "Blood", "N Engl J Med",
    # "Genes Dev", "EMBO J", "eLife",
]

BATCH_SIZE = 15
TOP_N = 10

OBSIDIAN_VAULT = Path(
    os.environ.get("VAULT_DIR")
    or Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/Vault"
)
OUTPUT_DIR = OBSIDIAN_VAULT / "paper" / "weekly report"

INTEREST_PROFILE = """
あなたは分子生物学の研究者のアシスタントです。以下の興味プロファイルに基づいて論文を評価してください。

【特に興味あり（スコア7〜10）】
- 転写制御・クロマチン・エピジェネティクス
- RNAスプライシング（スプライソソーム変異・MDS・白血病との関連含む）
- RNA生物学全般（RNA結合タンパク質、non-coding RNA、mRNA修飾 m6Aなど）
- 液-液相分離（LLPS）・biomolecular condensate・相分離による遺伝子制御
- 新規の分子機構の提唱（これまで知られていなかったメカニズムの発見）
- 創意工夫のある実験系・新技術（新規シーケンシング法、ゲノム編集の応用など）
- タンパク質複合体の構造と機能（特に遺伝子発現制御に関わるもの）

【興味あり（スコア5〜7）】
- 細胞生物学全般（哺乳類細胞）
- がん生物学（分子メカニズム寄りのもの）
- 翻訳制御・リボソーム生物学

【あまり興味なし（スコア1〜4）】
- 純粋な臨床試験・疫学研究・症例報告
- 感染症・免疫学（分子メカニズム色が薄いもの）
- 植物・酵母のみの研究（哺乳類への示唆がない場合）
- メタアナリシス・レビュー論文（原著論文を優先）
- 計算・バイオインフォのみ（wet実験の裏付けがないもの）
"""

# ── PubMed ────────────────────────────────────────────────────────────────────

PUBMED_ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_EFETCH  = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def get_week_range(start_date=None, end_date=None):
    if start_date and end_date:
        return start_date, end_date
    today = datetime.date.today()
    monday = today - datetime.timedelta(days=today.weekday())
    sunday = monday + datetime.timedelta(days=6)
    return monday, sunday


def format_week_title(start, end):
    return f"{start.strftime('%b')} {start.day} ~ {end.strftime('%b')} {end.day}"


def build_query(start, end):
    date_range = f"{start.strftime('%Y/%m/%d')}:{end.strftime('%Y/%m/%d')}[edat]"
    journal_terms = " OR ".join(f'"{j}"[Journal]' for j in TARGET_JOURNALS)
    return f"({journal_terms}) AND {date_range}"


def fetch_pmids(query):
    params = {"db": "pubmed", "term": query, "retmax": 500, "retmode": "json"}
    resp = requests.get(PUBMED_ESEARCH, params=params, timeout=30)
    resp.raise_for_status()
    pmids = resp.json()["esearchresult"]["idlist"]
    print(f"[PubMed] {len(pmids)} 件ヒット")
    return pmids

# ── PMC フォールバック ────────────────────────────────────────────────────────

PMC_EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def fetch_abstract_from_pmc(pmcid: str) -> str | None:
    try:
        params = {"db": "pmc", "id": pmcid, "rettype": "xml", "retmode": "xml"}
        resp = requests.get(PMC_EFETCH, params=params, timeout=30)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        texts = []
        for abs_elem in root.findall(".//abstract"):
            texts.append(" ".join(abs_elem.itertext()).strip())
        return " ".join(t for t in texts if t) or None
    except Exception as e:
        print(f"  [WARN] PMC取得エラー (PMCID {pmcid}): {e}")
        return None


def fetch_abstracts(pmids):
    if not pmids:
        return []
    params = {"db": "pubmed", "id": ",".join(pmids), "rettype": "abstract", "retmode": "xml"}
    resp = requests.post(PUBMED_EFETCH, data=params, timeout=60)
    resp.raise_for_status()

    root = ET.fromstring(resp.text)
    papers = []

    for article in root.findall(".//PubmedArticle"):
        try:
            pmid     = article.findtext(".//PMID", "")
            title    = article.findtext(".//ArticleTitle", "No title")
            abstract = " ".join(
                p.text or "" for p in article.findall(".//AbstractText") if p.text
            )
            journal  = article.findtext(".//Journal/Title", "")

            if not abstract:
                pmc_tag = article.find(".//ArticleId[@IdType='pmc']")
                if pmc_tag is not None:
                    pmcid = pmc_tag.text
                    print(f"  [PMC] PMID {pmid} → {pmcid} から取得を試みる...")
                    abstract = fetch_abstract_from_pmc(pmcid) or ""
                    if abstract:
                        print(f"  [PMC] 取得成功")
                if not abstract:
                    continue

            papers.append({
                "pmid":     pmid,
                "title":    title,
                "abstract": abstract,
                "journal":  journal,
                "url":      f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            })
        except Exception as e:
            print(f"  [WARN] パースエラー: {e}")

    return papers

# ── Gemini ────────────────────────────────────────────────────────────────────

GEMINI_API = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent"


def score_papers_with_gemini(papers):
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY が未設定です")

    scored = []

    for i in range(0, len(papers), BATCH_SIZE):
        batch = papers[i : i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        total_batches = (len(papers) + BATCH_SIZE - 1) // BATCH_SIZE
        print(f"[Gemini] バッチ {batch_num}/{total_batches} ({len(batch)}件) 評価中...")

        papers_json = json.dumps(
            [{"id": j, "title": p["title"], "abstract": p["abstract"], "journal": p["journal"]}
             for j, p in enumerate(batch)],
            ensure_ascii=False, indent=2,
        )

        prompt = f"""{INTEREST_PROFILE}

以下の論文リストを評価し、各論文を下記のJSON形式で返してください。
JSON配列のみを返し、それ以外のテキストは不要です。

[
  {{
    "id": <元のid（整数）>,
    "score": <1〜10の整数（10が最も興味深い）>,
    "highlights": <なぜ面白いか・何が新しいかを2〜3文で（日本語）。発見の新規性・使われた手法のユニークさ・分野への影響に着目>
  }},
  ...
]

論文リスト:
{papers_json}
"""

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2},
        }

        try:
            resp = requests.post(
                GEMINI_API,
                params={"key": api_key},
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=120,
            )
            resp.raise_for_status()
            content = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()

            results = json.loads(content)

            for r in results:
                paper = batch[r["id"]].copy()
                paper["score"]      = int(r.get("score", 0))
                paper["highlights"] = r.get("highlights", "")
                scored.append(paper)

        except Exception as e:
            print(f"  [ERROR] Gemini APIエラー: {e}")
            for p in batch:
                p2 = p.copy()
                p2.update({"score": 0, "highlights": "評価エラー"})
                scored.append(p2)

        time.sleep(5)

    return scored

# ── Obsidian ──────────────────────────────────────────────────────────────────

def save_to_obsidian(papers, week_start, week_end, run_date, dry_run=False):
    week_title = format_week_title(week_start, week_end)
    filename = f"{week_start.isoformat()} ~ {week_end.isoformat()}.md"

    if dry_run:
        print(f"\n[DRY-RUN] Obsidianファイル: {OUTPUT_DIR / filename}")
        for i, p in enumerate(papers, 1):
            print(f"\n  {i:2d}. [{p['score']:2d}/10] {p['title'][:70]}")
            print(f"       Journal: {p['journal']}")
            print(f"       Highlights: {p['highlights'][:120]}...")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    lines = [
        "---",
        f"date: {week_start.isoformat()}",
        f'week: "{week_title}"',
        f"papers_reviewed: {len(papers)}",
        f"created: {run_date.isoformat()}",
        "---",
        "",
        f"# Weekly Paper Digest: {week_title}",
        "",
    ]

    for i, paper in enumerate(papers, 1):
        lines += [
            f"## {i}. {paper['title']}",
            f"**Journal:** {paper['journal']} | [PubMed →]({paper['url']}) | Score: {paper['score']}/10",
            f"**Highlights:** {paper['highlights']}",
            "",
            "---",
            "",
        ]

    filepath = OUTPUT_DIR / filename
    filepath.write_text("\n".join(lines), encoding="utf-8")
    print(f"[Obsidian] 保存完了: {filepath}")

# ── メイン ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="PubMed 週次論文ダイジェスト → Obsidian")
    parser.add_argument("--start-date", type=str, help="開始日 YYYY-MM-DD（省略時は当週月曜）")
    parser.add_argument("--end-date",   type=str, help="終了日 YYYY-MM-DD（省略時は当週日曜）")
    parser.add_argument("--dry-run",    action="store_true", help="ファイル書き込みなし")
    args = parser.parse_args()

    start_date = datetime.date.fromisoformat(args.start_date) if args.start_date else None
    end_date   = datetime.date.fromisoformat(args.end_date)   if args.end_date   else None

    week_start, week_end = get_week_range(start_date, end_date)
    week_title = format_week_title(week_start, week_end)
    run_date   = datetime.date.today()

    print(f"\n{'='*60}")
    print(f"  PubMed → Gemini → Obsidian  週次論文ダイジェスト")
    print(f"  期間: {week_title}  |  {'DRY-RUN' if args.dry_run else '本番'}")
    print(f"{'='*60}\n")

    query = build_query(week_start, week_end)
    print(f"[PubMed] クエリ:\n  {query}\n")

    pmids = fetch_pmids(query)
    if not pmids:
        print("該当論文なし。終了。")
        return

    papers = fetch_abstracts(pmids)
    print(f"[PubMed] アブスト取得: {len(papers)} 件\n")

    scored = score_papers_with_gemini(papers)
    scored.sort(key=lambda x: x["score"], reverse=True)
    top_papers = scored[:TOP_N]

    print(f"\n{'─'*60}")
    print(f"  上位 {len(top_papers)} 件（スコア順）:")
    print(f"{'─'*60}")
    for i, p in enumerate(top_papers, 1):
        print(f"  {i:2d}. [{p['score']:2d}/10] {p['journal']:<30} {p['title'][:50]}...")

    print()
    save_to_obsidian(top_papers, week_start, week_end, run_date, dry_run=args.dry_run)

    print(f"\n✅ パイプライン完了！\n")


if __name__ == "__main__":
    main()
