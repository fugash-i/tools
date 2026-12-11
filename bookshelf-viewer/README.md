# bookshelf-viewer

Obsidian Vault の読書ノート・論文ノート・メモを、ブラウザで一覧表示するローカルのダッシュボード(NiceGUI)。書影つきのカード表示、検索、ダークモード切り替えに対応する。

## 使い方

```
conda create -n bookshelf-viewer python=3.12
conda activate bookshelf-viewer
pip install nicegui
VAULT_DIR="/path/to/Vault" python main.py     # http://localhost:8901
```

`VAULT_DIR` を省略すると iCloud 上の Obsidian Vault を読む。`launch.sh` は、起動済みでなければサーバーを立ててブラウザを開く。

- `bookshelf_tab.py`: 読書ノート
- `papers_tab.py`: 論文ノート
- `memos_tab.py`: メモ
- `notes.py`: ノートの読み込み共通処理
