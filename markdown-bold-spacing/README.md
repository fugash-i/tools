# markdown-bold-spacing

日本語の文中で、`**太字**` の内側の端が全角の括弧や句読点で、その外側に文字が続くと太字が認識されない問題を直すスクリプト。該当箇所の `**` の外側にだけ半角スペースを入れる。コードブロック・インラインコード・フロントマターは触らない。

```
python3 fix_bold_spacing.py /path/to/notes             # 変更候補を表示するだけ(dry-run)
python3 fix_bold_spacing.py /path/to/notes --verbose   # 変更前後の行も表示
python3 fix_bold_spacing.py /path/to/notes --apply     # 書き換える
```
