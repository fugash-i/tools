# tiff-to-jpg

ディレクトリ内の `.tif` / `.tiff` をImageMagick(`convert`)でJPGに一括変換する(品質90、メタデータは削除)。

```
python3 convert_tiffs.py     # スクリプトと同じフォルダのTIFFを変換
```

ImageMagick が必要(`brew install imagemagick`)。
