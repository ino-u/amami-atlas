# AMAMI ATLAS
奄美群島国立公園自然環境アトラス2023を、個人のフィールドワーク・ガイド業務・学習用に探しやすくする非公式のWebアプリ。

## GitHub Pagesに配置
1. GitHubで新しいリポジトリ `amami-atlas` を作成する。
2. このアーカイブを展開し、**index.html、style.css、app.js、sw.js、.nojekyll** をリポジトリのルートへアップロードする。必要なら README.md と prepare_atlas.py も追加できる。
3. リポジトリの Settings → Pages → Build and deployment で Deploy from a branch を選択し、main / (root) を選んで Save。
4. デプロイ後のURL（通常は `https://<ユーザー名>.github.io/amami-atlas/`）を開く。
5. 既存の区域図は変更不要。アトラス側の「区域図」から開ける。

## 個人利用と検索エンジン
index.htmlに noindex, nofollow, noarchive を設定済み。検索サービスが従う場合は検索結果への掲載を抑制するが、**認証やアクセス制限ではなく、非掲載も保証されない**。GitHub Pagesが公開の場合、URLを知る人は閲覧でき、公開リポジトリのコードやファイル名は検索対象となる場合がある。
robots.txtでクロールを禁止するとクローラーがnoindexを読めなくなるため、このプロジェクトではrobots.txtを追加していない。
公開リポジトリにはアプリ本体だけを置き、PDF・WebP・スクリーンショット・変換結果は置かないでください。
本当に非公開にする必要が生じたら、認証付きホスティングまたはローカル運用に切り替える。

## 使い方
- テーマ、キーワード、Map番号で全24資料を絞り込み。星アイコンはお気に入り。
- 最初は地図画像を含まない。各資料カードの「原本PDF」で公式資料を開く。
- PDFを保存し、アプリの「資料を取り込む」から選択する。ファイル名 atlas04.pdf〜atlas27.pdf からMap番号を自動判定。任意の名称でも資料を選択して取り込める。
- PDF.js（公開CDN）でブラウザ内の画像に変換し、IndexedDBに保存。次回は軽量画像を表示する。
- 「環境省から直接取り込む」は環境省側がCORSを許可している場合のみ使える。失敗したらPDFのダウンロードと手動取り込みを利用する。
- 画像を開き「＋」「−」「全体」で拡大・縮小。拡大時はドラッグまたはタッチスクロールで移動する。
- PDFの画像化は初回オンライン接続が必要。PDF.jsは外部ライブラリだが、ファイル内容はブラウザ内で処理する。PDF.jsによる変換が利用できない場合は下記の補助ツールでWebPにする。
- 保存先はブラウザの端末内ストレージ。別端末には引き継がれない。ブラウザのデータ削除やOSによる容量整理で消えることがある。サービスワーカーはHTTPSでアプリ本体をキャッシュするが、オフライン動作はブラウザのキャッシュ保持に依存する。

## 全資料をまとめてWebP変換（任意・Mac/Linux）
Python 3と pip を利用。プロジェクトディレクトリで以下を実行する。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pymupdf pillow
python prepare_atlas.py
```

既定では `~/Downloads/amami-atlas-personal/pdf/` に公式PDF、`~/Downloads/amami-atlas-personal/webp/` にWebPを保存する。公式一覧のリンクを確認してから取得する。
アプリでWebPフォルダ内の画像をまとめて選択する。生成画像はGitHubにアップロードしない。
高精細を優先する場合は `python prepare_atlas.py --long-edge 5600`。既にダウンロード済みの場合は `python prepare_atlas.py --input ~/Downloads/my-atlas-pdfs`。
元資料のページ数が1ページではない場合、補助ツールは勝手に一部を切り出さずPDFのままの取り込みを案内する。

## ローカルで試す
```sh
python3 -m http.server 8000
```
ブラウザで http://localhost:8000 を開く。サービスワーカーは本番HTTPSで有効。
GitHub Pagesで最初に導入する端末は、ローカル試用とは別の保存領域のため再取り込みが必要。

## 出典・注意
環境省「奄美群島国立公園自然環境アトラス2023」：
https://www.env.go.jp/park/amami/data/atlas.html

このアプリは環境省の公式製品ではない。地図と解説は取り込んだ原本を変換して表示する。資料の転載・公開に関しては環境省の利用条件や各図表の第三者権利を確認すること。刊行時点の分布・規制を最新情報として扱わない。
区域図は https://ino-u.github.io/amami-zone-map/ にリンクするのみ。地質等のGISレイヤー再構成、新旧比較、位置情報の重ね合わせは今後の拡張候補で、現版では未実装。
