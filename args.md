# gufo serve パラメーター一覧

- 対象: gufo 0.45.0 + 拡張 `muse_glimmer` 0.6.1(`docker-compose.gufo.yml` のイメージ)
- 出典: `gufo serve --help`、`gufo serve llm --help`、[公式ドキュメント](https://github.com/gufo-org/gufo/tree/main/docs)、[拡張のREADME](https://github.com/franzmoca/muse-glimmer-gufo-extension)
- 書式: `gufo serve [サーバーオプション] <種類> [モデルオプション]`
- 【使用中】は、今の `docker-compose.gufo.yml` で指定しているもの
- バイト数は単位なしの整数で書く(例: 16GiB = `17179869184`)

## 種類(サブコマンド)

1プロセスで動かせるモデルは1つ。省略すると `llm` になる。

- `llm`【使用中】: テキスト生成(`/v1/chat/completions`、`/v1/responses`、`/v1/completions`)
- `embedding`: 埋め込み(`/v1/embeddings`)
- `rerank`: 検索結果の並べ替え(`/v1/rerank` など)
- `asr`: 音声認識(`/v1/audio/transcriptions`)
- `tts`: 音声合成(`/v1/audio/speech`)
- `image`: 画像の生成と編集(`/v1/images/generations`、`/v1/images/edits`)
- `video`: 動画生成(`/v1/videos`)
- `decision`: 判定モデル(`/v1/systemone`)
- `audio-generation`: 音楽と効果音(実験的)
- `frame-postprocess`: 高解像度化とフレーム補間(実験的)
- `object-generation`: 3Dオブジェクト生成(実験的)

## サーバー(全種類共通)

- `-i, --host <IP>`【使用中: `0.0.0.0`】: 待ち受けアドレス。既定は `127.0.0.1`。コンテナ内では `0.0.0.0` が必要。認証機能はないので公開範囲に注意
- `-p, --port <N>`【使用中: `8000`】: 待ち受けポート。既定は `8080`
- `-j, --sessions <N>`: 同時に計算するリクエスト数。既定は `1`。増やすと、その分のコンテキスト用メモリも確保する
- `--max-connections <N>`: 同時HTTP接続数の上限。既定は `16`。超えた分は拒否
- `--max-request-bytes <N>`: リクエスト本文の最大サイズ。既定は128MiB。大きな画像を送るときに関係する
- `--no-download`: モデルIDで指定したモデルが未導入のとき、自動ダウンロードせずエラーにする

## ログ

- `--log-level <LEVEL>`: `error` / `warn` / `info` / `debug`。既定は `info`
- `-v, --verbose`: `--log-level=debug` の短縮形
- `--log-progress`: プロンプト処理と生成の進捗をログに出す。`info` 以上の詳しさが必要
- `--trace <PATH>`: リクエスト、実際に渡ったプロンプト、応答をJSON Linesで保存する。会話の全文が残るので、調査が終わったら消す

---

以下は `gufo serve llm` のオプション。

## モデル

- `-m, --model <PATH>`【使用中】: モデルIDまたはGGUFのパス。必須。分割ファイルは1つ目を指定
- `--mmproj <PATH>`【使用中】: 画像入力用のファイル
- `--served-model-name <ID>`【使用中: `gpt-4o-mini`】: APIで使うモデル名。複数回指定すると別名を追加でき、最初のものが主名になる
- `-c, --context <N>`【使用中: `40000`】: 1セッションのコンテキスト長。既定の `0` はモデル標準の長さ。Muse Glimmerの標準は262,144(約1.3GB/セッション)、最大は1,048,576
- `--enable-yarn`: 262,144を超えるコンテキストを使えるようにする。Qwen3.8 Flash-Next専用

## サンプリングの既定値

リクエスト側で指定した値が優先される。

- `-n, --max-tokens <N>`: 最大生成トークン数。既定の `-1` は、モデルが終えるかコンテキストが埋まるまで
- `-t, --temperature <T>`: ランダムさ。`0` は常に最有力のトークンを選ぶ。今のモデルの既定は `1`
- `--top-k <K>`: 上位K個だけを候補にする。`0` で無効。今のモデルの既定は `64`
- `--top-p <P>`: 確率の合計がPに達するまでの上位だけを候補にする。今のモデルの既定は `0.95`
- `--min-p <P>`: 最有力候補の確率のP倍以上だけを残す。今のモデルの既定は `0`(無効)
- `--min-keep <N>`: 上の絞り込みの後も最低N個は残す。今のモデルの既定は `0`
- `-s, --seed <N>`: 乱数シード。固定すると結果を再現しやすい。既定の `-1` は毎回ランダム
- `--repeat-penalty <N>`: 最近使ったトークンを出にくくする。`1.0` で無効(今のモデルの既定)
- `--repeat-last-n <N>`: 繰り返し抑制の対象にする直近のトークン数。`0` で無効。今のモデルの既定は `64`
- `--frequency-penalty <N>`: 生成中に使った回数に応じて出にくくする。今のモデルの既定は `0`(無効)
- `--presence-penalty <N>`: 一度でも使ったトークンを出にくくする。今のモデルの既定は `0`(無効)

## 思考(reasoning)の既定値

- `--think <MODE>`: 回答前に考えるか。`on` / `off` / `auto`。`auto` はモデルの既定に従う
- `--reasoning-effort <LEVEL>`: 考える深さ。`auto` / `minimal` / `low` / `medium` / `high` / `xhigh` / `max`。モデルへの指示であり、トークン数の上限ではない。Muse Glimmerは無指定だと `xhigh` 相当なので、速さ優先なら `low` が候補
- `--reasoning-budget <N>`: 思考に使えるトークン数の上限。`-1` は無制限(既定)、`0` は思考なし
- `--preserve-thinking <MODE>`: 過去ターンの思考内容も会話に残すか。`on` / `off` / `auto`。残すとコンテキストを消費する

## 投機的デコード(高速化)

小さなドラフトモデルが先の数トークンを予測し、本体がまとめて検証する。temperature 0なら、出力はドラフトなしと同じになる。

- `--speculative <MODE>`【使用中: `dflash2`】: 方式。`dflash2` / `mtp` / `dspark` / `off`。使える方式はモデルによる。Muse Glimmerは `dflash2` か `off`
- `--dflash-model <PATH>`【使用中】: DFlash2用のドラフトモデル。これだけ指定しても `dflash2` が有効になる
- `--mtp-model <PATH>`: MTP用のドラフトモデル(Qwen3.8 Flash-Nextなど)
- `--dspark-model <PATH>`: DSpark用のドラフトモデル(DeepSeek V4.1 Flash用)
- `-d, --draft-tokens <N>`: 廃止予定。指定しても無視される
- `--min-draft-tokens <N>`: 廃止予定。指定しても無視される
- `--draft-policy <POLICY>`: 廃止予定。指定しても無視される

## 待ち行列と制限

- `--max-pending <N>`: 空きセッションを待てるリクエスト数。既定は `16`。`0` にすると、満員時はすぐ `429` を返す
- `--max-pending-per-client <N>`: クライアントIPごとの待ち数の上限。既定は `--max-pending` と同じ
- `--request-timeout-ms <MS>`: 待ち時間を含むリクエストの制限時間。既定の `0` は無制限
- `--stall-timeout-ms <MS>`: 生成がこの時間進まなければプロセスを終了する。`60000` 以上で指定し、既定の `0` は無効。composeの `restart` と組み合わせると自動復旧に使える
- `--max-output-bytes <N>`: 1リクエストの最大出力サイズ。既定は1MiB
- `--max-buffered-output-bytes <N>`: ストリーミングで受信が遅いとき、1リクエストで溜めておける量。既定は64KiB。超えるとそのリクエストは失敗する
- `--max-buffered-output-total <N>`: 上の全リクエスト合計の上限。既定は256KiB
- `--prefill-chunk <N>`: 廃止予定。指定しても無視される

## キャッシュ

同じ書き出しの会話を再計算せずに使い回す仕組み。RAMキャッシュは標準で有効。

- `--cache-ram-bytes <N|off>`: RAMキャッシュの上限。既定の `0` は自動(空きRAMの半分、最大32GiB)。`off` で無効
- `--cache-ram-reserve-bytes <N>`: OSや他プロセス用に残すRAM。既定は4GiB。明示すると、自動設定時の「半分・最大32GiB」の制限がなくなり、残り全部をキャッシュに使う
- `--cache-disk <DIR>`: ディスクにも保存し、再起動後も使えるようにする。既定は無効。1つのディレクトリを使えるのは1サーバーだけ。コンテナでは書き込み可能なvolumeが必要
- `--cache-disk-bytes <N>`: ディスクキャッシュの上限。既定は8GiB
- `--cache-disk-staging-bytes <N>`: ディスク転送に使うRAMの量。既定の `0` は自動。通常は変更不要
- `--cache-disk-max-age <DURATION>`: この期間使われなかったディスクキャッシュを消す。`24h` や `7d` のように書く。既定は期限なし
- `--cache-events`: キャッシュの状態を見る `GET /cache` と `GET /cache/events` を有効にする(実験的)

## 2台構成(Tensor Parallel)

モデルを2台のマシンに分割する機能。ヘルプではQwen3.8 Flash-Next向けとされており、1台なら不要。

- `--tp-world-size <N>`: 使う台数。`1`(既定)か `2`
- `--tp-rank <N>`: このマシンの番号。`0`(既定)がHTTPを受け、`1` は計算だけを担当
- `--tp-bind <ADDR:PORT>`: rank 0側の待ち受けアドレス。指定ポートから+2までの3つを使う
- `--tp-peer <HOST:PORT>`: rank 1側で指定する、rank 0の `--tp-bind` のアドレス
- `--tp-token-file <PATH>`: 2台で共有する秘密鍵ファイル。32〜4096バイトのランダムな値で、権限は `0600` か `0400`
- `--tp-transport <MODE>`: 制御とキャッシュの通信方式。`tcp` か `rdma`。既定は、RDMA機器の組が見つかれば `rdma`、なければ `tcp`
- `--tp-rdma-device <NAME>`: 使用するRDMAデバイス。既定は自動選択
- `--tp-rdma-port <N>`: RDMAデバイスのポート。既定は `1`
- `--tp-gid-index <N>`: RDMAのGID番号。既定は、InfiniBandなら `0`、RoCEならそのポートのRoCE v2のGID

## LoRAとステアリング

対応状況はモデルによる。Muse Glimmerで使えるかは未確認。

- `--lora <PATH>`: LoRAアダプター(GGUF)を強さ1で登録。カンマ区切りで複数指定できる
- `--lora-scaled <PATH:SCALE>`: 強さを指定してLoRAを登録
- `--lora-init-without-apply`: 登録だけして、既定の強さをすべて0にする
- `--steering-ablation <PATH:SCALE>`: 制御ベクトルの方向の成分を、各層の出力から取り除く
- `--steering-addition <PATH:SCALE>`: 制御ベクトルを各層の出力に加える

## モデル固有

- `--current-date <YYYY-MM-DD>`: システムプロンプトに入る日付。既定は当日。固定すると、日付が変わってもキャッシュを使い回せるが、モデルはその日を今日だと思い込む。Muse Glimmer専用
- `--stream-experts[=<BOOL>]`: MoEの一部の重みをSSDから読みながら動かす。メモリに載らないときは自動で有効。DeepSeek V4.1 FlashとNemoChonk Nano用
- `--expert-cache-bytes <N>`: 上の機能で使うキャッシュの量。指定すると `--stream-experts` も有効になる。対象モデルは同じ

## その他

- `-h, --help`: ヘルプを表示。`gufo serve <種類> --help` で種類ごとのオプションを確認できる
