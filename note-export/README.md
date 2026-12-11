# note-export

note(note.com)の公開記事を、公開APIから取得してMarkdownと画像に書き出す。記事のURLにあるキー(`https://note.com/<ユーザー>/n/<キー>`)を渡す。

```
pip install markdownify beautifulsoup4
python3 fetch_missing.py 出力先フォルダ nb6fc1700a166 n96d848387904
```

出力は `出力先/日付-タイトル.md`(タイトルと日付のフロントマター付き)と `出力先/assets/`。記事一覧は `https://note.com/api/v2/creators/<ユーザー>/contents?kind=note&page=1` で調べられる。
