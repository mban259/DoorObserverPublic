# DoorObserver

冷蔵庫の扉の開閉を記録し、「長時間開けっ放し」「長時間まったく開閉がない」
といった異常を家族へ通知する、見守りのための小さなシステムです。
冷蔵庫は食事のたびに開けるため、その開閉は生活リズムの目安になります。
長時間まったく開閉がなければ、食事を取れていない、あるいは体調を
崩している可能性に、カメラなしで気づくことができます。
離れて暮らす家族の見守りとして、実際に家庭で運用しています。

> このリポジトリは公開用に作り直したもので、認証情報・通知先ID・
> 実データは含まれていません。すべて環境変数で設定します。

## 仕組み

```text
[M5StickC + 冷蔵庫の扉センサー]
        |  POST /insert  (本文: OPEN / CLOSE, Authorization: 共有シークレット)
        v
[Inserter (Flask)] ---- INSERT ----> [MySQL: door_log]
                                          |
                                          | SELECT 最新1行
                                          v
                              [Notifier] -- 閾値超過で通知 --> [LINE / Discord]
```

- 冷蔵庫の扉が開閉するたびに、センサー側デバイスが `OPEN` / `CLOSE` を送信します。
- Inserter は共有シークレットを照合し、UTC時刻と状態をMySQLへ追記します。
- Notifier は1時間ごとに最新行を確認し、開けっ放し／閉めっぱなしが
  既定で12時間を超えたら通知します。閾値は環境変数で変更できます。

「閉めっぱなしが長い＝食事や生活の動きがないかもしれない」という検知が
見守りの要点で、カメラのような映像を使わず、冷蔵庫の扉の開閉という
最小限の情報だけで異常に気づけるようにしています。

## 技術スタック

- Python 3.12 / Flask（受信API）
- MySQL 8（開閉ログの保存）
- LINE Messaging API（通知。旧LINE Notify版とDiscord版も同梱）
- Docker / Docker Compose（db・inserter・notifier の3コンテナ構成）
- M5StickC（冷蔵庫の扉センサー側デバイス。スケッチは `M5StickC/DoorSensor/`）

## 工夫点

- **最小権限のDBユーザー**: 書き込み用 `inserter` には INSERT のみ、
  通知用 `notifier` には SELECT のみを付与しています。
- **秘密情報の分離**: パスワード・トークン・通知先IDはすべて環境変数化し、
  `.env` は `.gitignore` 済みです。サンプルは `.env.example` を参照。
- **通知先の差し替え**: LINE Messaging API / LINE Notify / Discord の
  3実装を同じ判定ロジックで用意し、compose のコメント切り替えで選べます。
- **時刻はUTCで統一**して保存し、判定時のタイムゾーンずれを避けています。
- DBのヘルスチェックを待ってから Inserter を起動し、起動直後の
  接続失敗を避けています。

## セットアップ

前提: Docker と Docker Compose が使えること。LINE通知を使う場合は
LINE公式アカウントと Messaging API のチャネルアクセストークン、
通知先のグループID（またはユーザーID）が必要です。

```sh
cp .env.example .env
# .env を編集し、すべての値を自分のものに置き換える
docker compose up -d --build
```

動作確認（センサーの代わりに手でイベントを送る）:

```sh
SECRET_TOKEN=<.envに設定した値> ./Inserter/test.sh OPEN
SECRET_TOKEN=<.envに設定した値> ./Inserter/test.sh CLOSE
```

通知の閾値を短くして試す場合は `.env` の `OPEN_ALERT_HOURS` /
`CLOSE_ALERT_HOURS` / `CHECK_INTERVAL_SECONDS` を小さくしてください。

## M5StickC側（冷蔵庫の扉センサー）

`M5StickC/DoorSensor/DoorSensor.ino` がセンサー側のスケッチです。

- 磁気式ドアセンサー（リードスイッチ）を冷蔵庫の扉と本体に取り付け、
  M5StickC の GPIO26 と GND の間に接続します。`INPUT_PULLUP` で読むため、
  扉が閉じて接点がつながると LOW（= CLOSE）、開くと HIGH（= OPEN）に
  なります。
- 状態が変化したときだけ、Inserter の `POST /insert` へ
  `OPEN` / `CLOSE` を送信します。接点のチャタリング対策として
  2回読んで一致した場合のみ確定し、Wi-Fi が切れていたら
  再接続してから送信します。
- 必要なライブラリ: M5StickC、ArduinoHttpClient（Arduino IDE の
  ライブラリマネージャから導入）。

設定はスケッチと同じフォルダの `config.h` に分離しています。

```sh
cd M5StickC/DoorSensor
cp config.example.h config.h
# config.h を編集し、Wi-FiのSSID・パスワード、Inserterの
# アドレス、サーバー側 .env の SECRET_TOKEN と同じ値を設定する
```

`config.h` は `.gitignore` 済みです。実値をコミットしないでください。

## セキュリティ上の注意

- Inserter の認証は共有シークレット1つの簡易的なものです。
  家庭内ネットワークやVPN（例: Tailscale）の中での利用を想定しています。
  インターネットへ直接公開する場合は、TLS終端・強い認証・
  レート制限などを追加してください。
- `.env` の値は長くランダムなものにし、リポジトリへコミットしないでください。
- MySQLのポートは既定で localhost のみに公開しています。

## ディレクトリ構成

```text
.
├── docker-compose.yml
├── .env.example
├── initdb/                 # DB・テーブル・最小権限ユーザーの初期化
├── Inserter/               # Flask: センサーからの開閉イベント受信
├── MessagingAPINotifier/   # LINE Messaging API 通知（運用中）
├── Notifier/               # LINE Notify 通知（旧実装・参考）
├── DiscordNotifier/        # Discord 通知（任意）
└── M5StickC/DoorSensor/    # 冷蔵庫の扉センサー側スケッチ（config.h は要作成）
```
