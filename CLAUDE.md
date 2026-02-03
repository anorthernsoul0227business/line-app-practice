# CLAUDE.md - AI CLI向け説明書

## プロジェクト概要

LINE Messaging APIを使用した多言語対応ボット。Python + Flaskで構築。

## 技術スタック

- Python 3.x
- Flask（Webフレームワーク）
- line-bot-sdk v3（LINE公式SDK）
- 多言語対応: 日本語、英語、中国語、韓国語

## ファイル構成

```
LINEアプリ制作/
├── README.md           # プロジェクト概要
├── DEVLOG.md           # 開発ログ
├── CLAUDE.md           # 本ファイル（AI CLI向け説明書）
├── requirements.txt    # Python依存関係
├── .env.example        # 環境変数テンプレート
├── src/
│   ├── bot.py          # メインボットアプリケーション
│   └── i18n.py         # 多言語対応モジュール
├── locales/
│   ├── ja.json         # 日本語
│   ├── en.json         # 英語
│   ├── zh.json         # 中国語
│   └── ko.json         # 韓国語
└── tests/              # テストコード
```

## よく使うコマンド

```bash
# 依存関係インストール
pip install -r requirements.txt

# ボット起動
cd src && python bot.py

# テスト実行
pytest tests/
```

## コーディング規約

- PEP 8 準拠
- 型ヒントを使用
- docstringは日本語OK

## プロジェクト固有ルール

- コミット時は必ず `Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>` を付与
- 作業内容は DEVLOG.md に記録
- README.md には日々の詳細を追記しない

## API エンドポイント

- `POST /callback` - LINE Webhook
- `GET /health` - ヘルスチェック
