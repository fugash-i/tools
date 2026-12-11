# paper_check

PubMed から対象ジャーナルの新着論文を週次で取得し、Gemini で興味プロファイルに沿って採点し、上位の論文をまとめたダイジェストを Markdown で書き出す。

```
export GEMINI_API_KEY=...        # .env でもよい(.env.example 参照)
python fetch_papers.py           # 当週(月〜日)
python fetch_papers.py --start-date 2024-04-01 --end-date 2024-04-07
python fetch_papers.py --dry-run
```

- 対象ジャーナルと興味プロファイルは `fetch_papers.py` 冒頭で編集する。
- 出力先は `$VAULT_DIR/paper/weekly report/`(未設定なら iCloud 上の Obsidian Vault)。
- `weekly_papers.yml` は GitHub Actions で週次実行する場合の設定例。
