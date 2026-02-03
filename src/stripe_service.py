"""Stripe決済連携モジュール"""
import os
import stripe
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

stripe.api_key = os.environ.get('STRIPE_SECRET_KEY', '')

# Webhook署名検証用シークレット
WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')


def create_customer(email: str = None, name: str = None, metadata: dict = None) -> stripe.Customer:
    """Stripe顧客を作成"""
    return stripe.Customer.create(
        email=email,
        name=name,
        metadata=metadata or {}
    )


def get_customer(customer_id: str) -> Optional[stripe.Customer]:
    """Stripe顧客を取得"""
    try:
        return stripe.Customer.retrieve(customer_id)
    except stripe.error.InvalidRequestError:
        return None


def create_checkout_session(
    customer_id: str,
    price_id: str,
    success_url: str,
    cancel_url: str,
    line_user_id: str = None
) -> stripe.checkout.Session:
    """Checkout Sessionを作成（サブスクリプション用）

    Args:
        customer_id: Stripe顧客ID
        price_id: Stripe価格ID（事前にStripeダッシュボードで作成）
        success_url: 決済成功時のリダイレクトURL
        cancel_url: 決済キャンセル時のリダイレクトURL
        line_user_id: LINE ユーザーID（メタデータ用）
    """
    return stripe.checkout.Session.create(
        customer=customer_id,
        payment_method_types=['card'],
        line_items=[{
            'price': price_id,
            'quantity': 1,
        }],
        mode='subscription',
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            'line_user_id': line_user_id
        } if line_user_id else {}
    )


def create_billing_portal_session(customer_id: str, return_url: str) -> stripe.billing_portal.Session:
    """Billing Portalセッションを作成（サブスクリプション管理用）"""
    return stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=return_url
    )


def get_subscription(subscription_id: str) -> Optional[stripe.Subscription]:
    """サブスクリプションを取得"""
    try:
        return stripe.Subscription.retrieve(subscription_id)
    except stripe.error.InvalidRequestError:
        return None


def cancel_subscription(subscription_id: str) -> stripe.Subscription:
    """サブスクリプションをキャンセル（期間終了時）"""
    return stripe.Subscription.modify(
        subscription_id,
        cancel_at_period_end=True
    )


def verify_webhook_signature(payload: bytes, signature: str) -> dict:
    """Webhook署名を検証してイベントを取得

    Args:
        payload: リクエストボディ（bytes）
        signature: X-Stripe-Signature ヘッダー

    Returns:
        Stripeイベントオブジェクト

    Raises:
        stripe.error.SignatureVerificationError: 署名検証失敗
    """
    return stripe.Webhook.construct_event(
        payload, signature, WEBHOOK_SECRET
    )


def handle_webhook_event(event: dict) -> dict:
    """Webhookイベントを処理

    Returns:
        処理結果を含む辞書
        {
            'event_type': str,
            'line_user_id': str or None,
            'subscription_status': str or None,
            'subscription_id': str or None
        }
    """
    event_type = event['type']
    data = event['data']['object']

    result = {
        'event_type': event_type,
        'line_user_id': None,
        'subscription_status': None,
        'subscription_id': None,
        'customer_id': None
    }

    # Checkout完了（新規サブスクリプション）
    if event_type == 'checkout.session.completed':
        result['line_user_id'] = data.get('metadata', {}).get('line_user_id')
        result['customer_id'] = data.get('customer')
        result['subscription_id'] = data.get('subscription')
        result['subscription_status'] = 'active'

    # サブスクリプション更新
    elif event_type in ['customer.subscription.updated', 'customer.subscription.deleted']:
        result['subscription_id'] = data.get('id')
        result['customer_id'] = data.get('customer')
        result['subscription_status'] = data.get('status')

        # メタデータからLINE IDを取得（顧客に紐づけている場合）
        customer = get_customer(data.get('customer'))
        if customer:
            result['line_user_id'] = customer.metadata.get('line_user_id')

    # 支払い失敗
    elif event_type == 'invoice.payment_failed':
        result['subscription_id'] = data.get('subscription')
        result['customer_id'] = data.get('customer')
        result['subscription_status'] = 'past_due'

    return result
