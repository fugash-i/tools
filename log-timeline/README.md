# log-timeline

Obsidian の日記(`日記/YYYY-MM-DD.md`)と写真ライブラリから、手帳風のタイムラインを静的HTML 1ページとして生成する。

```
python3 build.py     # out/index.html と out/img/ を作る
```

- 日記の `## log`・`### health`・`### やったこと` と、その日の写真(日記の添付と Photos ライブラリ)を1日1ページにまとめる。「日」「月(カレンダー)」「タイムライン」の3つの見方がある。
- 写真は900pxのjpegにして `out/img/` に置く。
- 日記の置き場は `build.py` 冒頭の `VAULT` で、写真は `~/Pictures/Photos Library.photoslibrary` から読む(macOS のみ)。
- `out/` には日記と写真が入るため、このリポジトリには含めない。
