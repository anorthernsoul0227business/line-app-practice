# CLAUDE.md - AI CLI向け説明書

## プロジェクト概要

LINE Messaging API + Stripe決済を使用した多言語対応会員制ボット。
Python + Flaskで構築。プレミアム会員にクーポンを発行する機能を持つ。

## 技術スタック

- Python 3.x
- Flask（Webフレームワーク）
- line-bot-sdk v3（LINE公式SDK）
- Stripe（決済）
- SQLite（データベース）
- 多言語対応: 日本語、英語、中国語、韓国語

## ファイル構成

```
LINEアプリ制作/
├── README.md             # プロジェクト概要
├── DEVLOG.md             # 開発ログ
├── CLAUDE.md             # 本ファイル（AI CLI向け説明書）
├── requirements.txt      # Python依存関係
├── .env.example          # 環境変数テンプレート
├── src/
│   ├── bot.py            # メインボットアプリケーション
│   ├── i18n.py           # 多言語対応モジュール
│   ├── database.py       # SQLiteデータベース（ユーザー・クーポン管理）
│   ├── stripe_service.py # Stripe決済連携
│   └── coupon_service.py # クーポン管理
├── locales/
│   ├── ja.json           # 日本語
│   ├── en.json           # 英語
│   ├── zh.json           # 中国語
│   └── ko.json           # 韓国語
├── data/                 # SQLiteデータベースファイル（自動生成）
└── tests/                # テストコード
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

| エンドポイント | メソッド | 説明 |
|--------------|---------|------|
| `/callback` | POST | LINE Webhook |
| `/stripe/webhook` | POST | Stripe Webhook |
| `/health` | GET | ヘルスチェック |
| `/success` | GET | 決済成功ページ |
| `/cancel` | GET | 決済キャンセルページ |

## データベース構造

### users テーブル
- line_user_id: LINE ユーザーID
- stripe_customer_id: Stripe顧客ID
- language: 言語設定
- is_premium: プレミアム会員フラグ
- subscription_status: サブスクリプション状態
- subscription_id: StripeサブスクリプションID

### coupons テーブル
- code: クーポンコード
- coupon_type: 'percent' または 'fixed'
- value: 割引値
- expires_at: 有効期限

### user_coupons テーブル
- ユーザーとクーポンの紐付け
- 発行日時、使用日時を記録
