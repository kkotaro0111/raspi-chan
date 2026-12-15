# Pi Companion

Raspberry Pi 4 の小型 HDMI 画面で、双葉の妖精がときどき独り言をつぶやきます。顔の動きはプログラムで描画し、独り言は端末上の Qwen2.5 が生成します。話題が見つからないときや生成に失敗したときは黙って過ごします。

## 想定環境

- Raspberry Pi 4 Model B、RAM 4 GB、Debian 13 ARM64、CPython 3.13
- KMS で有効な HDMI-A-1 が 1280×720、/dev/dri/card1 と /dev/fb0 にアクセスできるユーザー
- systemd のユーザーセッション。デスクトップや別のプログラムが DRM master を使用中だと画面版は起動できません。
- 作業用に空き容量 3 GB 以上を推奨。画面版のモデルは約 1.12 GB、チャット用は約 491 MB

## 初回セットアップ

自分だけが書き込める場所に git clone するかアーカイブを展開し、その直下で実行します。取得先と固定ハッシュは各スクリプトにあります。OS パッケージの導入以外は一般ユーザーで実行してください。

```bash
sudo apt install python3 curl ca-certificates gcc libc6-dev libdrm2
./setup_runtime.sh
./get_model.sh 1.5
python3 setup_screen.py
./build_display.sh
python3 -m unittest
```

セットアップ時は GitHub、Hugging Face、Python のパッケージ配布サイト、Debian に接続します。配布物にはモデルやネイティブバイナリを含めていません。実行環境を取得済みの場合、setup_runtime.sh の再実行は不要です。

## HDMI 版の端末設定

設定ファイルは任意です。Python 標準の tomllib で読み込みます。初めて設定する場合は次のように準備します。

```bash
(umask 077; cp -n config.example.toml config.toml)
nano config.toml
```

- `[display]` の wake_hour は起床時刻、sleep_hour は就寝時刻です。0〜24の整数で、起床時刻より後に就寝時刻を指定します。10と24なら10時から日付が変わるまで起きています。interval_seconds は5〜86400秒です。
- `[llm]` の model は取得済みの "0.5" または "1.5" を指定します。`[character]` の name は通常の独り言の生成に使う名前で、空欄または24文字以内です。
- `[web]` の enabled を true にすると起動時に自動検索が有効になります。search_interval_minutes は通常の興味検索の最短間隔（30〜1440分）です。
- 変更は画面版の停止・起動で反映します。起動引数 `--seconds`、`--model`、`--web`、`--offline` が設定より優先されます。端末版の動作は変わりません。

## 画面に表示する

旧版の pi-companion-public が稼働中なら、更新前に `./display.sh stop` で停止してください。新版のサービス名は pi-companion です。初回の画面起動時に直下の履歴4ファイルを data/ に移します。同名ファイルが両方にある場合は起動を止めます。両方をバックアップしてから残す方を data/ に置いてください。

```bash
./display.sh start
./display.sh status
./display.sh stop
```

端末の現地時刻で9時から21時まで、標準で約60秒おきに発話を試みます。次の一言を生成している間は、前の吹き出しを残し、画面右下の小さな3点が順に明滅します。候補を見送ったときも、次の一言が決まるまで表示を保ちます。起動時や起床時は履歴があれば最後の一言を表示します。夜は吹き出しと点を消し、目を閉じます。

実行中はコンソールの代わりに専用画面を表示し、通常停止時に元に戻します。停止に時間がかかることがあります。再起動後の自動起動は設定しません。

**標準では自動検索を行いません。** Web の話題を使いたい場合だけ、停止してから次のコマンドで起動します。

```bash
./display.sh start --web
```

検索先と保存内容は [SECURITY.md](SECURITY.md) を確認してください。外部検索を止めるには stop 後に`./display.sh start --offline` で起動します。

### 好きなキーワードの豆知識を混ぜる

HDMI 版で自動検索が有効なときだけ使えます。初回は次のように[設定例](keywords.example.txt)をコピーして編集します。

```bash
(umask 077; cp -n keywords.example.txt keywords.txt)
nano keywords.txt
```

たとえば次のように、UTF-8 で検索語を1行に1件書きます。**選ばれた行はそのまま Yahoo! JAPAN に送信されます。** 個人情報や秘密は書かないでください。

```text
@percent=20
@minutes=10

東京スカイツリー 高さ
Raspberry Pi 4 メモリ
```

- ファイルの保存後は再起動不要です。次の生成準備から読み直します。通常起動から切り替えるときだけ、停止して `./display.sh start --web` で起動します。
- `@minutes` はキーワード検索全体の最短間隔（1〜1440分）です。前回の試行からこの時間が過ぎると、生成準備のたびに `@percent`（0〜100%）の確率で抽選します。上の例では10分経過後に毎回20%の確率で検索します。表示確率とは異なります。
- 空行と行頭の `#` は無視します。検索語は80文字以内。未検索の語、次に検索が古い語を優先します。適切な抜粋や生成結果が得られないときは表示を見送ることがあります。数字の照合は単位や事実の正しさを保証しません。
- `@percent=0` または全件コメントアウトでキーワード検索を止められます。通常の興味検索（初期値は最短30分間隔）は別枠です。すべての自動検索を止めるには `--offline` で再起動します。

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

- 直下に起動・セットアップ用のコマンドと設定ファイルがあります。HDMI 表示は `screen.py`、ターミナルでの独り言は `companion.py` が入口です。
- `raspi_chan/` に生成、検索、性格、画面出力などの内部処理をまとめています。モデルの比較は直下で `python3 -m raspi_chan.compare_models` を実行します。
- `prompts/` に生成文の文法とチャット用テンプレートがあります。
- `tests/` に自動テストがあります。直下で `python3 -m unittest` を実行します。
- `data/` は発話・検索履歴などの保存先です。`./screen.py --preview` の画像は `local/preview/preview.png` に出力します。どちらのディレクトリも Git 管理対象外です。

## 開発と配布

このリポジトリ直下で開発、テスト、実行します。`config.toml`、`keywords.txt`、`data/`、モデル、ログは端末に残ります。新しい公開ファイルは .gitignore の許可リストに追加してください。[公開前の確認事項](SECURITY.md)に従い、配布用アーカイブはコミット後に `git archive --format=tar.gz -o pi-companion.tar.gz HEAD` で作成します。

## ライセンス

このリポジトリの自作部分は [MIT License](LICENSE) です。別途取得する [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13304)、[Qwen 0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)、[Qwen 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)、[Pillow](https://pypi.org/project/pillow/13.0.0/)、[IPAフォント](https://packages.debian.org/trixie/fonts-ipafont-gothic)、[libdrm](https://packages.debian.org/trixie/libdrm-dev) には各配布元の条件が適用されます。
