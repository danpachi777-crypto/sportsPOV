独走　背番号7の視点　｜　Three.js

すぐに見る
Goal_Three.mp4　縦1080×1920、60fps、13.9秒。冒頭に「CG再現」と表示します。
Goal_Three.html　1ファイルで動く3D版。パソコンのChromeで開いて再生ボタンを押してください。ネット接続は不要です。
Cover.jpg　右足でシュートする瞬間を別の角度で撮った表紙です。

視点を動かす
画面をドラッグすると見回せます。ダブルクリックまたはRで元の視点に戻ります。
再生と一時停止はスペースまたはK、スロー再生はS、消音はM、全画面はFです。
左右キーで1秒、Shiftと左右キーで1コマずつ移動できます。横幅が十分なときは右側の場面名から再生できます。
WebGL 2対応のブラウザが必要です。3D版の滑らかさは端末によって変わります。負荷が高い場合は540pで再生してください。

編集
Edit/Goal_Three_Clean.mp4　タイトルを外した高画質の編集用映像
Edit/Mix.wav　完成音声
Edit/Ball.wav　ボールタッチとシュート
Edit/Steps.wav　足音、呼吸、衣擦れ
Edit/Pitch.wav　周囲の動きとネット
Edit/Stands.wav　歓声と拍手
Project/GoalThree.zip　Three.jsのコード、3Dモデル、動き、音声、素材生成・再書き出し用スクリプトと編集ガイド

確認資料
Review/Play.jpg、Kick.jpg　全編の代表場面とシュート前後のコマ
Review/Scenes.txt、Timeline.csv、Tracking.csv　見どころ、推定時刻、カメラとボールの位置
Review/Render.txt、Check.txt　連番・座標の照合と動画・音声の検査結果

制作方法
提供された画面録画の約0.72〜14.62秒を参考にした一人称CGです。選手の視線、見えない部分の動きや距離、観客の反応、音は推定と演出を含みます。前作と同じモデル、動き、合成音声を使い、3D映像は全編をThree.js r180で新たに描画しました。照明、影、ネットの変形、広角レンズをWebGL 2で処理しています。
動画用の文字入れ、音声の合成、MP4変換にはPythonとFFmpegを使用しました。BlenderやUnreal Engineはこの版の制作・再生には使っていません。
