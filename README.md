# Pi Companion

Raspberry Pi 4 の小型 HDMI 画面で、双葉の妖精がときどき独り言をつぶやきます。顔の動きはプログラムで描画し、独り言は端末上の Qwen2.5 が生成します。話題が見つからないときや生成に失敗したときは黙って過ごします。

## 想定環境

- Raspberry Pi 4 Model B、RAM 4 GB、Debian 13 ARM64、CPython 3.13
- KMS で有効な HDMI-A-1 が 1280×720、/dev/dri/card1 と /dev/fb0 にアクセスできるユーザー
- systemd のユーザーセッション。デスクトップや別のプログラムが DRM master を使用中だと画面版は起動できません。
- 作業用に空き容量 3 GB 以上を推奨。画面版のモデルは約 1.12 GB、チャット用は約 491 MB

## 初回セットアップ

自分だけが書き込める新しいディレクトリに展開し、直下で実行します。取得先と固定ハッシュは各スクリプトにあります。OS パッケージの導入以外は一般ユーザーで実行してください。

```bash
sudo apt install python3 curl ca-certificates gcc libc6-dev libdrm2
./setup_runtime.sh
./get_model.sh 1.5
python3 setup_screen.py
./build_display.sh
python3 -m unittest
```

セットアップ時は GitHub、Hugging Face、Python のパッケージ配布サイト、Debian に接続します。配布物にはモデルやネイティブバイナリを含めていません。実行環境を取得済みの場合、setup_runtime.sh の再実行は不要です。

## 画面に表示する

```bash
./display.sh start
./display.sh status
./display.sh stop
```

端末の現地時刻で9時から21時まで、標準で約60秒おきに発話を試みます。生成中で吹き出しがない場合は点が動きます。夜は目を閉じます。実行中はコンソールの代わりに専用画面を表示し、通常停止時に元に戻します。停止に時間がかかることがあります。再起動後の自動起動は設定しません。

**標準では自動検索を行いません。** Web の話題を使いたい場合だけ、停止してから次のコマンドで起動します。

```bash
./display.sh start --web
```

検索先と保存内容は [SECURITY.md](SECURITY.md) を確認してください。外部検索を止めるには stop 後にオプションなしで start します。

## ターミナルで試す

画面を使わずに試す場合、最初の2つのセットアップコマンド（setup_runtime.sh と get_model.sh 1.5）だけで独り言を生成できます。表示と同時に実行すると推論が遅くなることがあります。

```bash
./companion.py --once --model 1.5
# チャットや端末での対話には追加で 0.5B を取得
./get_model.sh 0.5
./chat.sh
```

チャットは /exit で終了します。明示的な検索は `./chat.sh --web "検索したい質問"` で利用できます。日本語や内容の正確さは保証されません。

## 構成

- screen.py、kms.py、kms.c が描画を担当します。
- mind.py、monologue.gbnf が生成・重複判定を行います。
- disposition.py、personality.py が気分・興味・仕草を制御します。
- curiosity.py、web_search.py が任意の外部検索を担当します。

## ライセンス

このリポジトリの自作部分は [MIT License](LICENSE) です。別途取得する [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13304)、[Qwen 0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)、[Qwen 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)、[Pillow](https://pypi.org/project/pillow/13.0.0/)、[IPAフォント](https://packages.debian.org/trixie/fonts-ipafont-gothic)、[libdrm](https://packages.debian.org/trixie/libdrm-dev) には各配布元の条件が適用されます。
