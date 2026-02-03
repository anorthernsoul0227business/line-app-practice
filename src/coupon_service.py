"""クーポン管理モジュール"""
import secrets
import string
from datetime import datetime, timedelta
from typing import Optional

from database import (
    create_coupon,
    get_coupon_by_code,
    get_user_by_line_id,
    get_user_coupons,
    issue_coupon_to_user,
    is_premium_user,
    get_connection
)


def generate_coupon_code(length: int = 8) -> str:
    """ランダムなクーポンコードを生成"""
    chars = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))


def create_percent_coupon(
    discount_percent: float,
    description: str = None,
    max_uses: int = None,
    valid_days: int = None
) -> dict:
    """割引率クーポンを作成

    Args:
        discount_percent: 割引率（0-100）
        description: 説明
        max_uses: 最大使用回数
        valid_days: 有効日数

    Returns:
        作成されたクーポン
    """
    code = generate_coupon_code()
    expires_at = None
    if valid_days:
        expires_at = (datetime.now() + timedelta(days=valid_days)).isoformat()

    return create_coupon(
        code=code,
        coupon_type='percent',
        value=discount_percent,
        description=description or f'{int(discount_percent)}%OFF クーポン',
        max_uses=max_uses,
        expires_at=expires_at
    )


def create_fixed_coupon(
    discount_amount: float,
    description: str = None,
    max_uses: int = None,
    valid_days: int = None
) -> dict:
    """固定金額割引クーポンを作成

    Args:
        discount_amount: 割引金額
        description: 説明
        max_uses: 最大使用回数
        valid_days: 有効日数

    Returns:
        作成されたクーポン
    """
    code = generate_coupon_code()
    expires_at = None
    if valid_days:
        expires_at = (datetime.now() + timedelta(days=valid_days)).isoformat()

    return create_coupon(
        code=code,
        coupon_type='fixed',
        value=discount_amount,
        description=description or f'{int(discount_amount)}円OFF クーポン',
        max_uses=max_uses,
        expires_at=expires_at
    )


def issue_coupon_to_premium_user(line_user_id: str, coupon_code: str) -> dict:
    """プレミアム会員にクーポンを発行

    Args:
        line_user_id: LINE ユーザーID
        coupon_code: クーポンコード

    Returns:
        {
            'success': bool,
            'message': str,
            'coupon': dict or None
        }
    """
    # プレミアム会員チェック
    if not is_premium_user(line_user_id):
        return {
            'success': False,
            'message': 'プレミアム会員限定のクーポンです',
            'coupon': None
        }

    # クーポン存在チェック
    coupon = get_coupon_by_code(coupon_code)
    if not coupon:
        return {
            'success': False,
            'message': 'クーポンが見つかりません',
            'coupon': None
        }

    # 有効期限チェック
    if coupon['expires_at']:
        if datetime.fromisoformat(coupon['expires_at']) < datetime.now():
            return {
                'success': False,
                'message': 'クーポンの有効期限が切れています',
                'coupon': None
            }

    # 使用回数チェック
    if coupon['max_uses'] and coupon['used_count'] >= coupon['max_uses']:
        return {
            'success': False,
            'message': 'クーポンの使用上限に達しています',
            'coupon': None
        }

    # ユーザー取得
    user = get_user_by_line_id(line_user_id)
    if not user:
        return {
            'success': False,
            'message': 'ユーザーが見つかりません',
            'coupon': None
        }

    # クーポン発行
    issue_coupon_to_user(user['id'], coupon['id'])

    return {
        'success': True,
        'message': 'クーポンを発行しました',
        'coupon': coupon
    }


def get_available_coupons_for_user(line_user_id: str) -> list[dict]:
    """ユーザーの利用可能なクーポン一覧を取得"""
    if not is_premium_user(line_user_id):
        return []

    return get_user_coupons(line_user_id)


def format_coupon_message(coupon: dict, lang: str = 'ja') -> str:
    """クーポン情報をメッセージ形式に整形"""
    if coupon['coupon_type'] == 'percent':
        value_str = f"{int(coupon['value'])}%OFF"
    else:
        value_str = f"{int(coupon['value'])}円OFF"

    messages = {
        'ja': f"クーポンコード: {coupon['code']}\n割引: {value_str}\n{coupon['description'] or ''}",
        'en': f"Coupon Code: {coupon['code']}\nDiscount: {value_str}\n{coupon['description'] or ''}",
        'zh': f"优惠码: {coupon['code']}\n折扣: {value_str}\n{coupon['description'] or ''}",
        'ko': f"쿠폰 코드: {coupon['code']}\n할인: {value_str}\n{coupon['description'] or ''}"
    }

    return messages.get(lang, messages['ja'])


def auto_issue_welcome_coupon(line_user_id: str) -> Optional[dict]:
    """新規プレミアム会員にウェルカムクーポンを自動発行

    Returns:
        発行されたクーポン、または既に発行済みの場合はNone
    """
    if not is_premium_user(line_user_id):
        return None

    # 既存クーポンがあれば発行しない
    existing = get_user_coupons(line_user_id)
    if existing:
        return None

    # ウェルカムクーポン作成
    coupon = create_percent_coupon(
        discount_percent=10,
        description='プレミアム会員ウェルカムクーポン',
        max_uses=1,
        valid_days=30
    )

    # ユーザーに発行
    user = get_user_by_line_id(line_user_id)
    if user:
        issue_coupon_to_user(user['id'], coupon['id'])

    return coupon
