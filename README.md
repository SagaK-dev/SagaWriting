# SagaWriting

日本語手書き風フォントの試作プロジェクト。添付の理科過去問PDFの手書き部分だけを参照し、手書きのない文字は Noto Sans CJK JP の輪郭を変形して補う。本人の未観測筆跡を再現したものではない。

## 実行 (Python 3.10+)
```sh
python -m pip install -r requirements.txt
python build.py /path/to/kosen_kakomn_science.pdf --base /path/to/NotoSansCJK-Regular.ttc --quick
python build.py /path/to/kosen_kakomn_science.pdf --base /path/to/NotoSansCJK-Regular.ttc
```
Windowsでは各パスを引用符で囲む。Noto Sans CJK JP Regular の TTC は index 0（単独 OTF も index 0）。公式配布元: https://github.com/notofonts/noto-cjk/tree/main/Sans

出力先 dist/: SagaWriting-Regular.ttf、coverage.json、preview.png。--quick は動作確認用で全字種を含まない。通常版はベースに存在する BMP CJK 統合漢字・拡張A、かな、英数字、記号を対象にする。常用漢字2136字の公式一覧による独立照合は未実施。全字形の目視検査も未実施。

元PDFは公開リポジトリに含めない。座標はPDFの該当版専用。coverage.jsonには出典ページと座標、直接抽出・推定の内訳、ハッシュを記録する。元PDFや生成した文字データを公開する前に利用権限を確認すること。派生フォントを再配布するときは Noto の SIL OFL 1.1 と著作権表示を同梱し、予約フォント名を使用しないこと。公式ライセンス: https://github.com/notofonts/noto-cjk/blob/main/Sans/LICENSE

現段階は prototype 0.1。文字の切れ、太さ、字間や漢字の細部に改善余地がある。全漢字の生成完了と実OSへのインストールは未検証。
