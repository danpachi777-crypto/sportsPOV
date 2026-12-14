# sportsPOV ｜ 独走

背番号7の選手がボールを受け、相手をかわして右足でゴールを決めるまでを一人称で追う、13.9秒のサッカーCGです。Three.js r180 と WebGL 2 で描画します。選手の視線や、映像から見えない動きには推定と演出を含みます。

[![受け取りからシュート、ネットが揺れるまでの連続カット](Delivery/Review/Play.jpg)](Delivery/Goal_Three.mp4)

## 見る

| ファイル | 内容 |
| --- | --- |
| [完成動画](Delivery/Goal_Three.mp4) | 縦1080×1920、60fps、音声付き MP4 |
| [視点を動かせる3D版](Delivery/Goal_Three.html) | 音声と3Dデータを含むオフライン用 HTML |
| [文字なし動画](Delivery/Edit/Goal_Three_Clean.mp4) | 編集用の高画質 MP4 |
| [編集用プロジェクト](Delivery/Project/GoalThree.zip) | ソース、3Dモデル、音声、再書き出し用スクリプト |
| [カバー画像](Delivery/Cover.jpg) | シュートの瞬間を別の角度で撮影した縦長の表紙 |

GitHub上でプレビューできないファイルは、ファイルページの **Download raw file** から保存してください。3D版は保存した `Goal_Three.html` をWebGL 2対応のChromeで開くと、ネット接続なしで再生できます。

ドラッグで周囲を見回し、ダブルクリックか **R** で正面に戻ります。**スペース** で再生・一時停止、**S** で0.5倍速、**M** で消音、**F** で全画面を切り替えます。画面の右側にある場面名からシュートまで移動できます。

## ソースから動かす

リポジトリのルートで次のコマンドを実行し、[ローカルのプレーヤー](http://127.0.0.1:8123/) を開きます。Three.js と描画素材は同梱しています。

```sh
python3 -m http.server 8123 --bind 127.0.0.1 --directory Web
```

[描画とカメラ](Web/scene.js)、[プレーヤー](Web/player.js)、[選手の動き](Source/motion.py)、[音響](Source/sound.py)を個別に編集できます。オフラインHTMLの生成手順と、macOSでのMP4の再書き出し方法は[編集ガイド](編集ガイド.txt)にまとめています。

[全834コマの座標](Delivery/Review/Tracking.csv) · [書き出し検査](Delivery/Review/Check.txt) · [Three.js ライセンス](Web/vendor/THREE-LICENSE.txt)
