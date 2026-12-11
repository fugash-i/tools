# セットアップ チェックリスト

## Step 1 ── Gemini API キーを取得する
- [ ] https://aistudio.google.com/apikey にアクセス
- [ ] 「APIキーを作成」→ キーをメモしておく（`AIza...` で始まる文字列）
- 無料枠: 1分15リクエスト・1日1500リクエスト（週1回の実行なら余裕）

---

## Step 2 ── 依存パッケージをインストール

```bash
pip install requests
```

---

## Step 3 ── 環境変数を設定

```bash
cp .env.example .env
# .env を編集して GEMINI_API_KEY を記入
```

実行時に読み込む:

```bash
export $(cat .env | xargs)
```

---

## Step 4 ── 動作確認（dry-run）

```bash
python fetch_papers.py --dry-run
```

ログに論文一覧とスコアが表示されればOK。Obsidianには何も書かれない。

---

## Step 5 ── 本番実行

```bash
python fetch_papers.py
```

`~/Library/Mobile Documents/iCloud~md~obsidian/Documents/Vault/paper/weekly report/`
に `YYYY-MM-DD ~ YYYY-MM-DD.md` が作成される。

---

## Step 6 ── 週1回の自動実行（任意）

macOS の launchd で毎週日曜に自動実行する場合:

```bash
# ~/Library/LaunchAgents/com.local.paper-digest.plist を作成
# StartCalendarInterval: Weekday=0 (日曜), Hour=9, Minute=0
```

または毎週手動で実行するだけでも十分。
