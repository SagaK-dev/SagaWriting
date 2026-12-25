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

## v0.3 — 実筆英字52字

v0.2のTTFを生成した後、今回の赤ペンの写真（大文字1行・小文字1行）をローカルで指定する。

```sh
python replace_latin.py /path/to/alphabet.jpeg --base dist/SagaWriting-Regular.ttf --out dist/v03/SagaWriting-Regular.ttf
```

写真専用の切り出し座標を使い、赤インクを抽出してA–Z・a–zの輪郭と字幅だけを置換する。28,069マッピングを維持し、英字52字以外の輪郭・字幅が変わらないことを再読み込みで検証済み。出力と同じ場所に検証JSONと latin-preview.png を生成する。細線のかすれ・太さや字間の均一性には改善余地があり、OSへのインストールは未検証。元写真とフォント本体は公開しない。

## v0.4 — 実筆ひらがな46字と派生36字

v0.3 の生成済みTTFを入力に、今回のひらがな写真を指定する。

```sh
python replace_hiragana.py /path/to/hiragana.jpeg --base dist/v03/SagaWriting-Regular.ttf --out dist/v04/SagaWriting-Regular.ttf
```

写真専用座標で赤インクを抽出し、局所的な色差と輪郭平滑化を用いて影やかすれに対処する。書き直し跡は切り出し範囲外。基本46字と濁音21字・半濁音5字・小書き10字を置換する。派生36字の記号・サイズは推定。28,069マッピングを維持し、82字以外の輪郭と横方向字幅は不変。元写真や生成フォントは公開しない。個別字形の完全な正確性、線幅統一、OSインストールは未確認。

## v0.5 — 実筆カタカナ46字・派生40字

v0.4 のTTFを入力に、今回のカタカナ写真を指定する。

```sh
python replace_katakana.py /path/to/katakana.jpeg --base dist/v04/SagaWriting-Regular.ttf --out dist/v05/SagaWriting-Regular.ttf
```

基本46字、濁音23字（ヴ・ヷ・ヺを含む）、半濁音5字、小書き12字（ヵ・ヶを含む）を置換。元写真専用の切り出し座標と赤色差処理を使用する。派生40字は推定。28,069マッピングを維持し、86字以外の輪郭・横方向字幅は不変。ヰ・ヱ・ヸ・ヹ、半角カナ、長音・中点は今回変更していない。写真・フォント本体は公開しない。線幅・輪郭のばらつき、OSインストールは今後の検証対象。

## v0.6 — 実筆数字・記号40字

v0.5 のTTFと今回の数字・記号写真を使用する。

```sh
python replace_symbols.py /path/to/symbols.jpeg --base dist/v05/SagaWriting-Regular.ttf --out dist/v06/SagaWriting-Regular.ttf
```

実筆40字と全角・半角派生26字を生成。既存58字を更新し、℃・←・↑・↓・±・√・≦・≧の8字を追加（合計28,077 Unicode マッピング）。数字は等幅、記号の高さ・位置は用途別に設定。写真3段目の4番目の記号は判別が難しいため除外し、÷の既存字形は維持する。濁点・半濁点は独立記号のみ更新し、既存の濁音・半濁音の合成字形は変更しない。結合記号、数学組版、OSインストールは未検証。元写真・フォント本体は公開しない。

## v0.7 — 原本照合と字形修正

v0.6のTTF、元PDF、英字・ひらがな・カタカナ・数字記号の写真4枚を使用する。Noto Sans CJK JP の元フォントも必要。

```sh
python audit_v07.py --latin alphabet.jpeg --hiragana hiragana.jpeg --katakana katakana.jpeg --symbols symbols.jpeg --pdf kosen_kakomn_science.pdf --prior dist/v06/SagaWriting-Regular.ttf --noto NotoSansCJK-Regular.ttc --out dist/v07
```

184字の写真直接抽出を局所色差・輪郭再抽出で改善。実筆の濁点・半濁点を利用して派生字を再生成。PDF由来で残存していた17漢字のうち9字を再切り出し、8字（天体細胞塩酸計算）は隣接文字の混入や欠損を避けるためNoto由来の推定字形に戻す。合計303字を更新し、28,077マッピングを維持。audit.json に入力と出力のハッシュ、文字ごとの直接抽出・派生・推定区分と座標を記録。comparison.png に旧版と新版を並べる。全150ページの追加筆跡探索、常用漢字独立照合、Windows等のネイティブ検証は未実施。PDF候補9字の完全性は保証しない。元資料とフォント本体は公開しない。

## v0.8 — 実筆漢字・部品合成

```sh
python kanji_v08.py kanji.jpeg --prior dist/v07/SagaWriting-Regular.ttf --out dist/v08
```

漢字写真から59字を抽出し、33字を左右・上下・三分割の手動レシピで推定合成する。左下の不明瞭な1字は未登録。全28,077マッピングを維持し、92字以外の輪郭・字幅が不変であることを確認する。audit.json、kanji-preview.png、source-review.png を出力する。部品の変形は簡易的で、偏・旁専用の異形や筆順を再現する学習モデルではない。残りの漢字は従来の推定字形を維持する。写真・フォント本体は公開しない。

### 原資料の取り扱い

元写真・スキャン・字形プレビュー（例: source-review.png）には本人の手書き資料が含まれるため、PNG・WebP・TIFF も Git の無視対象です。独自出力先を指定した場合も画像を誤って追加しないでください。生成された監査 JSON・プレビューを公開する前に内容を確認し、git add -f で無視設定を回避しないでください。
