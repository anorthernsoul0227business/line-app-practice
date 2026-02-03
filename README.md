# LINE アプリ制作

LINE Messaging API を使用した多言語対応ボット

## 概要

このプロジェクトはLINE Messaging APIとの連携を学習・実践するためのテストプロジェクトです。

## 機能

- LINE Messaging API によるメッセージ送受信
- 多言語対応（日本語・英語・中国語・韓国語）
- ユーザーごとの言語設定保持

## セットアップ

### 1. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 2. 環境変数の設定

```bash
cp .env.example .env
# .env ファイルを編集してLINE APIの認証情報を設定
```

### 3. LINE Developersでチャネル作成

1. [LINE Developers Console](https://developers.line.biz/console/) にアクセス
2. Messaging API チャネルを作成
3. Channel Access Token と Channel Secret を取得
4. `.env` ファイルに設定

### 4. 起動

```bash
cd src
python bot.py
```

## システム構成

```
LINEアプリ制作/
├── src/
│   ├── bot.py      # メインボットアプリケーション
│   └── i18n.py     # 多言語対応モジュール
├── locales/        # 言語ファイル（ja/en/zh/ko）
├── tests/          # テストコード
└── requirements.txt
```
