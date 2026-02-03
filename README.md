# LINE アプリ制作

LINE Messaging API + Stripe決済を使用した多言語対応会員制ボット

## 概要

このプロジェクトはLINE Messaging APIとStripe決済の連携を学習・実践するためのテストプロジェクトです。

## 機能

- LINE Messaging API によるメッセージ送受信
- 多言語対応（日本語・英語・中国語・韓国語）
- Stripe サブスクリプション決済
- プレミアム会員向けクーポン発行

## セットアップ

### 1. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 2. 環境変数の設定

```bash
cp .env.example .env
# .env ファイルを編集
```

### 3. LINE Developersでチャネル作成

1. [LINE Developers Console](https://developers.line.biz/console/) にアクセス
2. Messaging API チャネルを作成
3. Channel Access Token と Channel Secret を取得
4. `.env` ファイルに設定

### 4. Stripeの設定

1. [Stripe Dashboard](https://dashboard.stripe.com/) にアクセス
2. APIキー（Secret Key）を取得
3. 商品と価格を作成し、Price IDを取得
4. Webhookを設定（`/stripe/webhook`エンドポイント）
5. `.env` ファイルに設定

### 5. 起動

```bash
cd src
python bot.py
```

## システム構成

```
LINEアプリ制作/
├── src/
│   ├── bot.py            # メインボットアプリケーション
│   ├── i18n.py           # 多言語対応モジュール
│   ├── database.py       # SQLiteデータベース
│   ├── stripe_service.py # Stripe決済連携
│   └── coupon_service.py # クーポン管理
├── locales/              # 言語ファイル（ja/en/zh/ko）
├── data/                 # SQLiteデータベースファイル
├── tests/                # テストコード
└── requirements.txt
```

## ボットコマンド

| コマンド | 機能 |
|---------|------|
| 言語 / language / 语言 / 언어 | 言語設定 |
| 会員登録 / subscribe / 会员注册 / 회원가입 | プレミアム会員登録 |
| クーポン / coupon / 优惠券 / 쿠폰 | クーポン一覧 |
| マイページ / mypage / 我的页面 / 마이페이지 | 会員情報 |
| ヘルプ / help / 帮助 / 도움말 | ヘルプ表示 |
