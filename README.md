# SagaWriting

日本語手書き風フォントの試作。PDFの手書き候補45字を抽出し、それ以外は Noto Sans CJK JP の輪郭を決定的に変形する。本人の未観測筆跡を再現したものではない。

## v0.2 — 全字種生成 (Python 3.11+)

```sh
python -m pip install -r requirements.txt
python build_v2.py /path/to/kosen_kakomn_science.pdf --base /path/to/NotoSansCJK-Regular.ttc
```

Noto Sans CJK JP の CFF TTC/OTF を使用する。TTC の JP index は通常0。Windowsではパスに空白があれば引用符で囲む。公式配布元: https://github.com/notofonts/noto-cjk/tree/main/Sans

出力: dist/SagaWriting-Regular.ttf、coverage.json、preview.png。v0.1 の画像ベース試作は build.py --quick で利用可能。

### 常用漢字の独立照合

文化庁の平成22年常用漢字表に対応する2136字のUTF-8テキストを用意し、重複や異体字を確認してから以下を実行する。

```sh
python build_v2.py /path/to/kosen_kakomn_science.pdf --base /path/to/NotoSansCJK-Regular.ttc --joyo joyo.txt
```

リストは2136個の異なる漢字（連続または空白区切り）であること。リストを省略すると NOT_CHECKED。PASS は入力リストと cmap の照合成功を意味し、リストの公式性や各字形の正しさを保証しない。文化庁索引: https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/kanji/joyokanjisakuin/

### ローカル試験結果

28,069 Unicode マッピング、直接抽出候補45、ベクター補完28,024。必須文字欠落0、意図しない空輪郭0。元PDFの筆跡候補は目視確認が必要で、混在する太さや形の差が残る。常用漢字一覧との独立照合、全字目視、Windowsインストールは未実施。詳細は STATUS.md。

元PDF・生成フォントを公開リポジトリには置かない。座標はPDFの該当版専用。元PDFや文字データの公開前に権利を確認すること。Noto派生フォントの再配布時は、元の著作権表示と SIL OFL 1.1 全文を同梱し、予約フォント名を使用しないこと。公式ライセンス: https://github.com/notofonts/noto-cjk/blob/main/Sans/LICENSE
