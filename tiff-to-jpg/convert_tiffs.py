import subprocess
import glob
import os

DEFAULT_DIR = os.path.dirname(os.path.abspath(__file__))
def convert_tiffs_to_jpgs(input_directory= DEFAULT_DIR):
    """
    指定されたディレクトリ内のすべてのTIFF (.tiff, .tif) ファイルを
    JPG (.jpg) ファイルに変換します。

    Args:
        input_directory (str): 処理対象のディレクトリパス。デフォルトはカレントディレクトリ。
    """
    
    # .tiff と .tif の両方の拡張子を検索
    tiff_files = glob.glob(os.path.join(input_directory, "*.[tT][iI][fF][fF]"))
    tiff_files.extend(glob.glob(os.path.join(input_directory, "*.[tT][iI][fF]")))

    if not tiff_files:
        print(f"ディレクトリ '{input_directory}' にTIFFファイルが見つかりませんでした。")
        return

    print(f"{len(tiff_files)} 個のTIFFファイルが見つかりました。変換を開始します...")

    success_count = 0
    fail_count = 0

    for tiff_file in tiff_files:
        # 出力ファイル名を作成 (例: image.tiff -> image.jpg)
        base_name = os.path.splitext(tiff_file)[0]
        jpg_file = base_name + ".jpg"

        # ImageMagickの 'convert' コマンドを構築
        # -quality 90 はJPGの品質を指定（0-100、お好みで調整してください）
        # -strip はメタデータ（Exif情報など）を削除し、ファイルサイズを小さくします
        command = [
            "convert",
            tiff_file,
            "-quality",
            "90",
            "-strip",
            jpg_file
        ]

        try:
            # コマンドを実行
            subprocess.run(command, check=True, capture_output=True, text=True)
            print(f"✅ 変換成功: {tiff_file} -> {jpg_file}")
            success_count += 1
        except subprocess.CalledProcessError as e:
            # コマンド実行が失敗した場合
            print(f"❌ 変換失敗: {tiff_file}")
            print(f"   エラー: {e.stderr}")
            fail_count += 1
        except FileNotFoundError:
            # 'convert' コマンドが見つからない場合
            print("エラー: ImageMagickの 'convert' コマンドが見つかりません。")
            print("ImageMagickがインストールされ、PATHが通っているか確認してください。")
            return

    print("\n--- 処理完了 ---")
    print(f"成功: {success_count} 件")
    print(f"失敗: {fail_count} 件")

# --- 実行 ---
if __name__ == "__main__":
    # カレントディレクトリのTIFFファイルを変換
    convert_tiffs_to_jpgs()
    
    # 特定のディレクトリを指定する場合 (例: "images" フォルダ内)
    # convert_tiffs_to_jpgs("images")