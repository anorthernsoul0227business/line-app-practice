"""LINE Messaging API ボット メインモジュール（Stripe決済・クーポン機能付き）"""
import os
from flask import Flask, request, abort
from linebot.v3 import WebhookHandler
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    ReplyMessageRequest,
    TextMessage,
    QuickReply,
    QuickReplyItem,
    MessageAction,
    URIAction,
    TemplateMessage,
    ButtonsTemplate,
)
from linebot.v3.webhooks import (
    MessageEvent,
    TextMessageContent,
    FollowEvent,
)
from linebot.v3.exceptions import InvalidSignatureError
from dotenv import load_dotenv

from i18n import (
    t, set_user_language, get_user_language,
    SUPPORTED_LANGUAGES, get_language_name, load_translations
)
from database import (
    init_db, get_or_create_user, update_user,
    is_premium_user, get_user_by_line_id
)
from stripe_service import (
    create_customer, create_checkout_session,
    create_billing_portal_session, verify_webhook_signature,
    handle_webhook_event
)
from coupon_service import (
    get_available_coupons_for_user, format_coupon_message,
    auto_issue_welcome_coupon
)

load_dotenv()

app = Flask(__name__)

# LINE API設定
configuration = Configuration(
    access_token=os.environ.get('LINE_CHANNEL_ACCESS_TOKEN', '')
)
handler = WebhookHandler(os.environ.get('LINE_CHANNEL_SECRET', ''))

# Stripe設定
STRIPE_PRICE_ID = os.environ.get('STRIPE_PRICE_ID', '')
BASE_URL = os.environ.get('BASE_URL', 'http://localhost:5000')


@app.before_request
def before_first_request():
    """初回リクエスト前の初期化"""
    init_db()
    load_translations()


@app.route('/callback', methods=['POST'])
def callback():
    """LINE Webhookエンドポイント"""
    signature = request.headers.get('X-Line-Signature', '')
    body = request.get_data(as_text=True)

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)

    return 'OK'


@app.route('/stripe/webhook', methods=['POST'])
def stripe_webhook():
    """Stripe Webhookエンドポイント"""
    payload = request.get_data()
    signature = request.headers.get('Stripe-Signature', '')

    try:
        event = verify_webhook_signature(payload, signature)
    except Exception as e:
        app.logger.error(f'Stripe webhook error: {e}')
        abort(400)

    result = handle_webhook_event(event)

    # サブスクリプション状態を更新
    if result['line_user_id'] and result['subscription_status']:
        is_active = result['subscription_status'] == 'active'
        update_user(
            result['line_user_id'],
            is_premium=1 if is_active else 0,
            subscription_status=result['subscription_status'],
            subscription_id=result['subscription_id'],
            stripe_customer_id=result['customer_id']
        )

        # 新規プレミアム会員にウェルカムクーポン発行
        if is_active:
            auto_issue_welcome_coupon(result['line_user_id'])

    return 'OK'


@app.route('/health', methods=['GET'])
def health_check():
    """ヘルスチェック用エンドポイント"""
    return {'status': 'ok'}


@app.route('/success', methods=['GET'])
def payment_success():
    """決済成功ページ"""
    return '<html><body><h1>登録完了</h1><p>LINEアプリに戻ってください。</p></body></html>'


@app.route('/cancel', methods=['GET'])
def payment_cancel():
    """決済キャンセルページ"""
    return '<html><body><h1>キャンセル</h1><p>LINEアプリに戻ってください。</p></body></html>'


@handler.add(FollowEvent)
def handle_follow(event):
    """友だち追加時の処理"""
    user_id = event.source.user_id

    # ユーザー作成
    get_or_create_user(user_id)

    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[
                    TextMessage(text=t('welcome', user_id)),
                    TextMessage(text=t('help', user_id))
                ]
            )
        )


@handler.add(MessageEvent, message=TextMessageContent)
def handle_message(event):
    """テキストメッセージ受信時の処理"""
    user_id = event.source.user_id
    text = event.message.text.lower().strip()

    # ユーザー確認・作成
    user = get_or_create_user(user_id)
    lang = get_user_language(user_id)

    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)

        # 言語変更コマンド
        if text in ['言語', 'language', '语言', '언어']:
            handle_language_select(line_bot_api, event, user_id)
            return

        # 言語選択の処理
        if text.startswith('lang:'):
            handle_language_change(line_bot_api, event, user_id, text)
            return

        # ヘルプコマンド
        if text in ['ヘルプ', 'help', '帮助', '도움말']:
            line_bot_api.reply_message(
                ReplyMessageRequest(
                    reply_token=event.reply_token,
                    messages=[TextMessage(text=t('help', user_id))]
                )
            )
            return

        # 会員登録コマンド
        if text in ['会員登録', 'subscribe', '会员注册', '회원가입']:
            handle_subscribe(line_bot_api, event, user_id)
            return

        # クーポンコマンド
        if text in ['クーポン', 'coupon', '优惠券', '쿠폰']:
            handle_coupon_list(line_bot_api, event, user_id)
            return

        # マイページコマンド
        if text in ['マイページ', 'mypage', '我的页面', '마이페이지']:
            handle_mypage(line_bot_api, event, user_id)
            return

        # エコー（デフォルト動作）
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=t('echo', user_id, message=event.message.text))]
            )
        )


def handle_language_select(line_bot_api, event, user_id):
    """言語選択メニューを表示"""
    quick_reply = QuickReply(
        items=[
            QuickReplyItem(
                action=MessageAction(label=get_language_name(lang), text=f'lang:{lang}')
            )
            for lang in SUPPORTED_LANGUAGES
        ]
    )
    line_bot_api.reply_message(
        ReplyMessageRequest(
            reply_token=event.reply_token,
            messages=[
                TextMessage(
                    text=t('language_select', user_id),
                    quick_reply=quick_reply
                )
            ]
        )
    )


def handle_language_change(line_bot_api, event, user_id, text):
    """言語を変更"""
    lang_code = text.split(':')[1]
    if set_user_language(user_id, lang_code):
        # DBにも保存
        update_user(user_id, language=lang_code)
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=t('language_changed', user_id))]
            )
        )


def handle_subscribe(line_bot_api, event, user_id):
    """プレミアム会員登録処理"""
    if is_premium_user(user_id):
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=t('premium_already', user_id))]
            )
        )
        return

    # Stripe顧客作成
    user = get_user_by_line_id(user_id)
    if not user.get('stripe_customer_id'):
        customer = create_customer(metadata={'line_user_id': user_id})
        update_user(user_id, stripe_customer_id=customer.id)
        customer_id = customer.id
    else:
        customer_id = user['stripe_customer_id']

    # Checkout Session作成
    session = create_checkout_session(
        customer_id=customer_id,
        price_id=STRIPE_PRICE_ID,
        success_url=f'{BASE_URL}/success',
        cancel_url=f'{BASE_URL}/cancel',
        line_user_id=user_id
    )

    # 登録ページへのリンクを送信
    line_bot_api.reply_message(
        ReplyMessageRequest(
            reply_token=event.reply_token,
            messages=[
                TemplateMessage(
                    alt_text=t('premium_register', user_id),
                    template=ButtonsTemplate(
                        text=t('premium_register', user_id),
                        actions=[
                            URIAction(label='登録ページへ', uri=session.url)
                        ]
                    )
                )
            ]
        )
    )


def handle_coupon_list(line_bot_api, event, user_id):
    """クーポン一覧を表示"""
    if not is_premium_user(user_id):
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=t('coupon_premium_only', user_id))]
            )
        )
        return

    coupons = get_available_coupons_for_user(user_id)
    lang = get_user_language(user_id)

    if not coupons:
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=t('coupon_none', user_id))]
            )
        )
        return

    coupon_messages = [t('coupon_list_title', user_id)]
    for coupon in coupons:
        coupon_messages.append(format_coupon_message(coupon, lang))

    line_bot_api.reply_message(
        ReplyMessageRequest(
            reply_token=event.reply_token,
            messages=[TextMessage(text='\n\n'.join(coupon_messages))]
        )
    )


def handle_mypage(line_bot_api, event, user_id):
    """マイページを表示"""
    user = get_user_by_line_id(user_id)
    is_premium = is_premium_user(user_id)

    status_key = 'mypage_status_premium' if is_premium else 'mypage_status_free'
    status_text = f"{t('mypage_title', user_id)}\n\n{t(status_key, user_id)}"

    messages = [TextMessage(text=status_text)]

    # プレミアム会員は管理ページへのリンクを表示
    if is_premium and user.get('stripe_customer_id'):
        try:
            portal = create_billing_portal_session(
                user['stripe_customer_id'],
                return_url=BASE_URL
            )
            messages.append(
                TemplateMessage(
                    alt_text=t('mypage_manage', user_id),
                    template=ButtonsTemplate(
                        text=t('mypage_manage', user_id),
                        actions=[
                            URIAction(label='会員管理', uri=portal.url)
                        ]
                    )
                )
            )
        except Exception:
            pass

    line_bot_api.reply_message(
        ReplyMessageRequest(
            reply_token=event.reply_token,
            messages=messages
        )
    )


if __name__ == '__main__':
    init_db()
    load_translations()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
