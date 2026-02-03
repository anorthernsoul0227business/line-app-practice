"""LINE Messaging API ボット メインモジュール"""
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
    SUPPORTED_LANGUAGES, get_language_name
)

load_dotenv()

app = Flask(__name__)

# LINE API設定
configuration = Configuration(
    access_token=os.environ.get('LINE_CHANNEL_ACCESS_TOKEN', '')
)
handler = WebhookHandler(os.environ.get('LINE_CHANNEL_SECRET', ''))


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


@app.route('/health', methods=['GET'])
def health_check():
    """ヘルスチェック用エンドポイント"""
    return {'status': 'ok'}


@handler.add(FollowEvent)
def handle_follow(event):
    """友だち追加時の処理"""
    user_id = event.source.user_id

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

    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)

        # 言語変更コマンド
        if text in ['言語', 'language', '语言', '언어']:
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
            return

        # 言語選択の処理
        if text.startswith('lang:'):
            lang_code = text.split(':')[1]
            if set_user_language(user_id, lang_code):
                line_bot_api.reply_message(
                    ReplyMessageRequest(
                        reply_token=event.reply_token,
                        messages=[TextMessage(text=t('language_changed', user_id))]
                    )
                )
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

        # エコー（デフォルト動作）
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=t('echo', user_id, message=event.message.text))]
            )
        )


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
