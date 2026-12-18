import asyncio
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import html
import io
import json
import logging
import os
import random
import re
import threading
import time
import urllib.parse
import urllib.request

from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Update,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Security: Set BOT_TOKEN in your environment variables / Render Dashboard (never hardcode)
BOT_TOKEN = (os.getenv("BOT_TOKEN") or "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "5300458939"))
DEFAULT_CHANNEL_ID = (os.getenv("CHANNEL_ID") or "-1001234567890").strip()
PORT = int(os.getenv("PORT", "10000"))

RENDER_EXTERNAL_URL = (os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
KEEP_ALIVE_INTERVAL = int(os.getenv("KEEP_ALIVE_INTERVAL", "240"))

UPI_ID = (os.getenv("UPI_ID") or "").strip()
UPI_NAME = (os.getenv("UPI_NAME") or "UGESH Store").strip()
DEFAULT_QR_URL = (os.getenv("QR_CODE_URL") or "").strip()

# Default timers (all editable live from /admin -> Timers & Rules)
AUTO_DELETE_SECONDS = 240
INVITE_MSG_DELETE_SECONDS = 180
INVITE_LINK_EXPIRY_MINUTES = 10
EXPIRY_CHECK_INTERVAL_SECONDS = 60
REMINDER_BEFORE_HOURS = 24

STATE_FILE = os.getenv("STATE_FILE", "bot_state.json")
STATE_LOCK = threading.Lock()

RAW_BASE = "https://raw.githubusercontent.com/jajffkaudh-hue/Kushal96/main/Video"

PHOTO_FILES = [
    "IMG_20261121_204600_168.jpg",
    "IMG_20261121_204603_721.jpg",
    "IMG_20261121_204849_819.jpg",
    "IMG_20261121_204859_639.jpg",
    "IMG_20261121_204931_068.jpg",
    "IMG_20261121_205105_911.jpg",
    "IMG_20261121_205405_922.jpg",
    "IMG_20261121_205428_884.jpg",
    "IMG_20261121_205434_054.jpg",
    "IMG_20261121_205435_772.jpg",
]

BUTTON_STYLES = {
    "primary": "Blue (Primary)",
    "success": "Green (Success)",
    "danger": "Red (Danger)",
    "default": "Default",
}

PREMIUM_EMOJI_IDS = [
    "6271791595314483981",  # 0
    "6269129909591873567",  # 1
    "6269089154647200653",  # 2
    "6271496672795168606",  # 3
    "6073375582391899017",  # 4
    "6140740125795027085",  # 5
    "4956436416142771580",  # 6
    "4956436416142771580",  # 7
    "4958928536556536627",  # 8
    "4956722293460960020",  # 9
    "4956720180337050608",  # 10
    "4956250031741993892",  # 11
    "4958534696645428119",  # 12
    "4956420859771225351",  # 13
    "4958714479681471536",  # 14
    "4956601110958703616",  # 15
    "4958617898751886363",  # 16
    "4956222745814762495",  # 17
    "6120898777046847624",  # 18
]

DEFAULT_PREMIUM_EMOJIS = {
    "sparkle": PREMIUM_EMOJI_IDS[0],
    "user": PREMIUM_EMOJI_IDS[1],
    "globe": PREMIUM_EMOJI_IDS[2],
    "id": PREMIUM_EMOJI_IDS[3],
    "admin": PREMIUM_EMOJI_IDS[4],
    "box": PREMIUM_EMOJI_IDS[5],
    "note": PREMIUM_EMOJI_IDS[6],
    "money": PREMIUM_EMOJI_IDS[7],
    "qr": PREMIUM_EMOJI_IDS[8],
    "order": PREMIUM_EMOJI_IDS[9],
    "bank": PREMIUM_EMOJI_IDS[10],
    "check": PREMIUM_EMOJI_IDS[11],
    "complain": PREMIUM_EMOJI_IDS[12],
    "guide": PREMIUM_EMOJI_IDS[13],
    "timer": PREMIUM_EMOJI_IDS[14],
    "color": PREMIUM_EMOJI_IDS[15],
    "star": PREMIUM_EMOJI_IDS[16],
    "fire": PREMIUM_EMOJI_IDS[17],
    "crown": PREMIUM_EMOJI_IDS[18],
}

DEFAULT_SLOTS = [
    {
        "id": "plan_weekly",
        "key": "weekly",
        "label": "Weekly",
        "button_name": "Weekly Plan (7 Days)",
        "duration_days": 7,
        "price": 150,
        "style": "primary",
        "text": "7 days full VIP channel access. Payment approve hote hi one-time private invite link milega.",
        "qr": "",
        "media_type": "",
        "media_value": "",
        "enabled": True,
    },
    {
        "id": "plan_15days",
        "key": "15days",
        "label": "15 Days",
        "button_name": "15 Days Plan",
        "duration_days": 15,
        "price": 249,
        "style": "danger",
        "text": "15 days VIP channel access with automatic invite link & expiry management.",
        "qr": "",
        "media_type": "",
        "media_value": "",
        "enabled": True,
    },
    {
        "id": "plan_1month",
        "key": "1month",
        "label": "1 Month",
        "button_name": "1 Month Plan (30 Days)",
        "duration_days": 30,
        "price": 399,
        "style": "success",
        "text": "30 days VIP channel access. Best starter monthly plan with fast admin verification.",
        "qr": "",
        "media_type": "",
        "media_value": "",
        "enabled": True,
    },
    {
        "id": "plan_6months",
        "key": "6months",
        "label": "6 Months",
        "button_name": "6 Months Plan (180 Days)",
        "duration_days": 180,
        "price": 1499,
        "style": "primary",
        "text": "6 months uninterrupted VIP channel access. Huge savings over monthly renewals.",
        "qr": "",
        "media_type": "",
        "media_value": "",
        "enabled": True,
    },
    {
        "id": "plan_1year",
        "key": "1year",
        "label": "1 Year",
        "button_name": "1 Year Plan (365 Days)",
        "duration_days": 365,
        "price": 2499,
        "style": "danger",
        "text": "Full 1 year VIP access to our private Telegram channel with priority support.",
        "qr": "",
        "media_type": "",
        "media_value": "",
        "enabled": True,
    }
]

DEFAULT_CHANNELS = [
    {
        "id": "ch_main",
        "title": "VIP Private Channel",
        "chat_id": "-1001234567890",
        "enabled": True,
    },
    {
        "id": "ch_backup",
        "title": "Backup VIP Channel",
        "chat_id": "",
        "enabled": False,
    }
]

DEFAULT_COUPONS = {
    "WELCOME10": {
        "code": "WELCOME10",
        "type": "percent",
        "value": 10,
        "max_uses": 100,
        "used": 0,
        "enabled": True,
    },
    "FLAT50": {
        "code": "FLAT50",
        "type": "flat",
        "value": 50,
        "max_uses": 50,
        "used": 0,
        "enabled": True,
    }
}

DEFAULT_BANNED_IDS = [

]

DEFAULT_WELCOME_TEXT = "{em_sparkle} <b>WELCOME, {mention}!</b> {em_crown}\n\n{em_user} <b>User:</b> {mention}\n{em_globe} <b>Username:</b> {username}\n{em_id} <b>Chat ID:</b> <code>{chat_id}</code>\n\n{em_star} Apna subscription plan chunein (auto-expiry & private invite link):"
DEFAULT_HOW_TO_USE = "<b>HOW TO USE THIS BOT</b>\n\n1. Neeche diye gaye plans mein se apna option chunein (Weekly / 15 Days / 1 Month / 6 Months / 1 Year).\n2. QR code scan karke payment karein aur <b>Check Payment</b> dabayein.\n3. Admin approve karte hi aapko <b>One-Time Private Channel URL</b> milega.\n4. Invite URL message kuch minutes baad <b>auto-delete & expire</b> ho jayega.\n5. Plan expire hone par channel se member <b>auto-remove</b> ho jayega. Renew karke phir join karein!\n6. Apna active plan dekhne ke liye <b>/mysub</b> command use karein."
DEFAULT_INVITE_MSG = "<b>PAYMENT APPROVED — PRIVATE ACCESS LINK</b>\n\n<b>Order ID:</b> <code>{order_id}</code>\n<b>Plan:</b> {plan_name} ({duration_days} days)\n<b>Expires On:</b> {expires_at}\n\n<b>Join Channel URL:</b>\n{invite_link}\n\n<i>Important: Yeh single-use link {link_expiry_min} min mein expire hoga aur yeh message {msg_delete_sec} sec baad auto-delete ho jayega.</i>"
DEFAULT_REMINDER_MSG = "<b>SUBSCRIPTION EXPIRING SOON</b>\n\nAapka <b>{plan_name}</b> subscription <b>{expires_at}</b> ko expire hone wala hai.\nChannel access continue rakhne ke liye abhi renew karein!"
DEFAULT_EXPIRED_MSG = "<b>SUBSCRIPTION EXPIRED</b>\n\nAapka <b>{plan_name}</b> plan expire ho gaya hai aur aapko channel se automatically remove kar diya gaya hai.\nDobara join karne ke liye neeche Renew button dabayein."
DEFAULT_MAINTENANCE_MSG = "<b>Bot abhi maintenance mein hai.</b>\nKripya kuch der baad dobara try karein."
DEFAULT_BROADCAST_SIG = ""

DEFAULT_STATE = {
    "admin_chat_id": 5300458939,
    "channel_id": DEFAULT_CHANNEL_ID,
    "channels": DEFAULT_CHANNELS,
    "welcome_text": DEFAULT_WELCOME_TEXT,
    "how_to_use_text": DEFAULT_HOW_TO_USE,
    "invite_message_text": DEFAULT_INVITE_MSG,
    "expiry_reminder_text": DEFAULT_REMINDER_MSG,
    "expired_kick_text": DEFAULT_EXPIRED_MSG,
    "maintenance_message": DEFAULT_MAINTENANCE_MSG,
    "broadcast_signature": DEFAULT_BROADCAST_SIG,
    "global_qr": "",
    "settings": {
        "media_auto_delete_seconds": AUTO_DELETE_SECONDS,
        "invite_msg_delete_seconds": INVITE_MSG_DELETE_SECONDS,
        "invite_link_expiry_minutes": INVITE_LINK_EXPIRY_MINUTES,
        "expiry_check_interval_seconds": EXPIRY_CHECK_INTERVAL_SECONDS,
        "reminder_before_hours": REMINDER_BEFORE_HOURS,
        "auto_kick_enabled": True,
        "auto_revoke_invite_enabled": True,
        "expiry_reminder_enabled": True,
        "coupons_enabled": True,
        "referral_enabled": True,
        "referral_bonus_days": 2,
        "force_join_enabled": False,
        "force_join_channel_id": "",
        "force_join_channel_url": "",
        "maintenance_mode": False,
        "analytics_enabled": True,
    },
    "premium_emojis": DEFAULT_PREMIUM_EMOJIS,
    "slots": DEFAULT_SLOTS,
    "coupons": DEFAULT_COUPONS,
    "banned_users": DEFAULT_BANNED_IDS,
    "known_users": {},
    "referrals": {},
    "orders": {},
    "subscribers": {},
    "payments_log": [],
    "pending_url_cleanups": [],
}

_EXPIRY_TASK_STARTED = False


def fmt_ts(ts: float | int) -> str:
    try:
        dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
        return dt.strftime("%d %b %Y %H:%M UTC")
    except Exception:
        return "N/A"


def fmt_remaining(expires_at: float) -> str:
    diff = int(expires_at - time.time())
    if diff <= 0:
        return "Expired"
    days, rem = divmod(diff, 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)
    if days > 0:
        return f"{days}d {hours}h"
    if hours > 0:
        return f"{hours}h {mins}m"
    return f"{mins}m"


def parse_channel_id(raw: str | int | None) -> int | str | None:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    if s.startswith("@"):
        return s
    try:
        return int(s)
    except ValueError:
        return s


def get_active_channels(state: dict) -> list[dict]:
    channels = state.get("channels")
    result = []
    if isinstance(channels, list):
        for ch in channels:
            if isinstance(ch, dict) and ch.get("enabled", True) and str(ch.get("chat_id") or "").strip():
                result.append(ch)
    if not result:
        fallback = str(state.get("channel_id") or DEFAULT_CHANNEL_ID or "").strip()
        if fallback:
            result.append({"id": "ch_main", "title": "VIP Channel", "chat_id": fallback, "enabled": True})
    return result


def format_premium_emoji(emoji_id: str, fallback: str) -> str:
    eid = (emoji_id or "").strip()
    if eid.isdigit():
        return f'<tg-emoji emoji-id="{eid}">{html.escape(fallback)}</tg-emoji>'
    return fallback


def strip_tg_emojis(text: str) -> str:
    return re.sub(r"<tg-emoji\b[^>]*>(.*?)</tg-emoji>", r"\1", text, flags=re.DOTALL)


def get_emoji_pack(state: dict, plain_fallback: bool = False) -> dict[str, str]:
    pe = state.get("premium_emojis") if isinstance(state, dict) else {}
    pe = pe if isinstance(pe, dict) else {}
    fallbacks = {
        "sparkle": "✨",
        "user": "👤",
        "globe": "🌐",
        "id": "🆔",
        "admin": "🛠️",
        "box": "📦",
        "note": "📝",
        "money": "💰",
        "qr": "📲",
        "order": "🧾",
        "bank": "🏦",
        "check": "✅",
        "complain": "📢",
        "guide": "📖",
        "timer": "⏳",
        "color": "🎨",
        "star": "⭐",
        "fire": "🔥",
        "crown": "👑",
    }
    if plain_fallback:
        return fallbacks
    return {
        key: format_premium_emoji(pe.get(key, DEFAULT_PREMIUM_EMOJIS[key]), fb)
        for key, fb in fallbacks.items()
    }


def get_settings(state: dict) -> dict:
    base = json.loads(json.dumps(DEFAULT_STATE["settings"]))
    raw = state.get("settings")
    if isinstance(raw, dict):
        base.update(raw)
    return base


def get_target_admin_chat_id(state: dict) -> int:
    raw_cid = state.get("admin_chat_id")
    try:
        val = int(raw_cid)
        if val != 0:
            return val
    except Exception:
        pass
    return ADMIN_ID


def is_authorized_admin(user_id: int, state: dict) -> bool:
    if user_id == ADMIN_ID and ADMIN_ID != 0:
        return True
    target_cid = get_target_admin_chat_id(state)
    if user_id == target_cid and target_cid != 0:
        return True
    return False


def is_user_banned(user_id: int, state: dict) -> bool:
    if is_authorized_admin(user_id, state):
        return False
    banned = state.get("banned_users") or []
    return user_id in banned or str(user_id) in [str(x) for x in banned]


def record_known_user(state: dict, user, referrer_id: int | None = None) -> None:
    if not user:
        return
    users = state.setdefault("known_users", {})
    uid_s = str(user.id)
    now = time.time()
    entry = users.get(uid_s)
    if not isinstance(entry, dict):
        entry = {
            "user_id": user.id,
            "full_name": user.full_name or "User",
            "username": user.username or "Not set",
            "joined_at": now,
            "last_seen": now,
            "referred_by": None,
            "ref_rewarded": False,
        }
        if referrer_id and referrer_id != user.id:
            entry["referred_by"] = referrer_id
    else:
        entry["full_name"] = user.full_name or entry.get("full_name", "User")
        entry["username"] = user.username or entry.get("username", "Not set")
        entry["last_seen"] = now
        if referrer_id and referrer_id != user.id and not entry.get("referred_by"):
            entry["referred_by"] = referrer_id
    users[uid_s] = entry


def apply_coupon_discount(state: dict, code: str, base_price: int) -> tuple[bool, int, str]:
    settings = get_settings(state)
    if not settings.get("coupons_enabled", True):
        return False, base_price, "Coupons are currently disabled."
    clean = (code or "").strip().upper()
    c = (state.get("coupons") or {}).get(clean)
    if not isinstance(c, dict) or not c.get("enabled", True):
        return False, base_price, "Invalid or inactive coupon code."
    max_uses = int(c.get("max_uses") or 0)
    used = int(c.get("used") or 0)
    if max_uses > 0 and used >= max_uses:
        return False, base_price, "This coupon usage limit is reached."
    c_type = str(c.get("type") or "percent")
    val = int(c.get("value") or 0)
    if c_type == "percent":
        discount = int(round(base_price * min(99, max(1, val)) / 100))
    else:
        discount = min(base_price - 1, max(0, val))
    final_price = max(1, base_price - discount)
    return True, final_price, f"Applied {clean} (saved ₹{base_price - final_price})"


def load_state() -> dict:
    with STATE_LOCK:
        if not os.path.exists(STATE_FILE):
            return json.loads(json.dumps(DEFAULT_STATE))
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            out = json.loads(json.dumps(DEFAULT_STATE))
            if isinstance(raw, dict):
                try:
                    cid = int(raw.get("admin_chat_id"))
                    if cid != 0:
                        out["admin_chat_id"] = cid
                except Exception:
                    pass
                if isinstance(raw.get("channel_id"), (str, int)):
                    out["channel_id"] = str(raw["channel_id"]).strip()
                if isinstance(raw.get("channels"), list) and len(raw["channels"]) > 0:
                    out["channels"] = raw["channels"]
                for key in (
                    "welcome_text",
                    "how_to_use_text",
                    "invite_message_text",
                    "expiry_reminder_text",
                    "expired_kick_text",
                    "maintenance_message",
                    "broadcast_signature",
                ):
                    if isinstance(raw.get(key), str) and (raw[key].strip() or key == "broadcast_signature"):
                        out[key] = raw[key]
                if isinstance(raw.get("global_qr"), str):
                    out["global_qr"] = raw["global_qr"]
                if isinstance(raw.get("settings"), dict):
                    out["settings"].update(raw["settings"])
                pe = raw.get("premium_emojis")
                if isinstance(pe, dict):
                    for k, v in pe.items():
                        if isinstance(v, str) and v.strip().isdigit():
                            out["premium_emojis"][k] = v.strip()
                slots = raw.get("slots")
                if isinstance(slots, list) and len(slots) == 5:
                    for idx in range(5):
                        if isinstance(slots[idx], dict):
                            out["slots"][idx].update(slots[idx])
                for dict_key in ("coupons", "known_users", "referrals", "orders", "subscribers"):
                    if isinstance(raw.get(dict_key), dict):
                        out[dict_key] = raw[dict_key]
                for list_key in ("banned_users", "payments_log", "pending_url_cleanups"):
                    if isinstance(raw.get(list_key), list):
                        out[list_key] = raw[list_key]
            return out
        except Exception as e:
            logger.warning(f"State load fallback: {e}")
            return json.loads(json.dumps(DEFAULT_STATE))


def save_state(state: dict) -> None:
    with STATE_LOCK:
        tmp_path = f"{STATE_FILE}.tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, STATE_FILE)
        except Exception as e:
            logger.warning(f"State save failed: {e}")


async def safe_reply_text(
    message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    disable_web_page_preview: bool = True,
):
    try:
        return await message.reply_text(
            text=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=disable_web_page_preview,
        )
    except Exception as exc:
        logger.warning(f"HTML reply fallback triggered: {exc}")
        return await message.reply_text(
            text=strip_tg_emojis(text),
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=disable_web_page_preview,
        )


async def safe_send_message(
    bot,
    chat_id: int | str,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    disable_web_page_preview: bool = True,
):
    try:
        return await bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=disable_web_page_preview,
        )
    except Exception as exc:
        logger.warning(f"HTML send fallback triggered: {exc}")
        return await bot.send_message(
            chat_id=chat_id,
            text=strip_tg_emojis(text),
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=disable_web_page_preview,
        )


async def check_force_join_ok(bot, user_id: int, state: dict) -> bool:
    if is_authorized_admin(user_id, state):
        return True
    settings = get_settings(state)
    if not settings.get("force_join_enabled", False):
        return True
    fj_ch = parse_channel_id(settings.get("force_join_channel_id"))
    if not fj_ch:
        return True
    try:
        member = await bot.get_chat_member(chat_id=fj_ch, user_id=user_id)
        return member.status in ("creator", "administrator", "member", "restricted")
    except Exception as e:
        logger.warning(f"Force-join check failed for {user_id}: {e}")
        return True


async def send_force_join_prompt(target_message, state: dict) -> None:
    settings = get_settings(state)
    fj_url = str(settings.get("force_join_channel_url") or "").strip()
    if not fj_url:
        raw_ch = str(settings.get("force_join_channel_id") or "").strip()
        if raw_ch.startswith("@"):
            fj_url = f"https://t.me/{raw_ch[1:]}"
    rows = []
    if fj_url:
        rows.append([InlineKeyboardButton("Join Required Channel", url=fj_url)])
    rows.append([make_styled_button("I Have Joined / Verify", "verify_fj", "success")])
    await safe_reply_text(
        target_message,
        "<b>CHANNEL JOIN REQUIRED</b>\n\nPlans dekhne se pehle hamara official channel join karein, phir <b>Verify</b> dabayein.",
        reply_markup=InlineKeyboardMarkup(rows),
    )


async def _delete_messages_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    job_data = context.job.data if context.job else None
    if not isinstance(job_data, dict):
        return
    chat_id = job_data.get("chat_id")
    msg_ids = job_data.get("message_ids") or []
    for mid in msg_ids:
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=mid)
        except Exception:
            pass


async def _async_sleep_delete(bot, chat_id: int, msg_ids: list[int], delay: int) -> None:
    await asyncio.sleep(max(1, delay))
    for mid in msg_ids:
        try:
            await bot.delete_message(chat_id=chat_id, message_id=mid)
        except Exception:
            pass


def schedule_auto_delete(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_ids: list[int], delay: int) -> None:
    valid_ids = [m for m in message_ids if isinstance(m, int) and m > 0]
    if not valid_ids:
        return
    if context.job_queue is not None:
        context.job_queue.run_once(
            _delete_messages_job,
            when=max(1, delay),
            data={"chat_id": chat_id, "message_ids": valid_ids},
        )
    else:
        asyncio.create_task(_async_sleep_delete(context.bot, chat_id, valid_ids, delay))


async def kick_member_from_channel(bot, channel_id: int | str | None, user_id: int) -> tuple[bool, str]:
    target = parse_channel_id(channel_id)
    if not target:
        return False, "Channel ID not set"
    try:
        await bot.ban_chat_member(chat_id=target, user_id=user_id)
        try:
            await bot.unban_chat_member(chat_id=target, user_id=user_id, only_if_banned=True)
        except Exception as ue:
            logger.warning(f"Unban after kick warning for {user_id}: {ue}")
        return True, "Removed"
    except Exception as e:
        logger.error(f"Kick member {user_id} from {target} failed: {e}")
        return False, str(e)


async def revoke_invite_safely(bot, channel_id: int | str | None, invite_link: str) -> bool:
    target = parse_channel_id(channel_id)
    if not target or not invite_link:
        return False
    try:
        await bot.revoke_chat_invite_link(chat_id=target, invite_link=invite_link)
        return True
    except Exception as e:
        logger.debug(f"Revoke link skipped ({invite_link}): {e}")
        return False


async def delete_message_safely(bot, chat_id: int, message_id: int) -> bool:
    if not chat_id or not message_id:
        return False
    try:
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
        return True
    except Exception:
        return False


async def grant_subscription_and_send_link(
    bot,
    user_id: int,
    chat_id: int,
    full_name: str,
    username: str,
    slot: dict,
    order_id: str,
    price_paid: int,
    coupon_code: str = "",
    source_label: str = "Payment Approved",
) -> tuple[bool, list[str], str]:
    state = load_state()
    settings = get_settings(state)
    em = get_emoji_pack(state)

    plan_name = str(slot.get("button_name") or slot.get("label") or "VIP Plan")
    duration_days = max(1, int(slot.get("duration_days") or 7))
    link_expiry_min = max(1, int(settings.get("invite_link_expiry_minutes") or 10))
    msg_delete_sec = max(15, int(settings.get("invite_msg_delete_seconds") or 180))
    channels = get_active_channels(state)

    now = time.time()
    subs = state.setdefault("subscribers", {})
    uid_key = str(user_id)
    existing = subs.get(uid_key)
    if isinstance(existing, dict) and existing.get("status") == "active" and float(existing.get("expires_at", 0)) > now:
        expires_at = float(existing["expires_at"]) + duration_days * 86400
    else:
        expires_at = now + duration_days * 86400

    invite_items: list[dict] = []
    invite_expires_at = int(now + link_expiry_min * 60)
    errors: list[str] = []

    for ch in channels:
        ch_target = parse_channel_id(ch.get("chat_id"))
        ch_title = str(ch.get("title") or ch.get("chat_id") or "VIP Channel")
        if not ch_target:
            continue
        try:
            invite_obj = await bot.create_chat_invite_link(
                chat_id=ch_target,
                member_limit=1,
                expire_date=invite_expires_at,
                name=f"{order_id[:16]}_{user_id}",
            )
            invite_items.append(
                {
                    "channel_id": str(ch.get("chat_id")),
                    "title": ch_title,
                    "url": invite_obj.invite_link,
                    "revoked": False,
                }
            )
        except Exception as e:
            errors.append(f"{ch_title}: {e}")
            logger.error(f"Invite link creation failed for {ch_target}: {e}")

    links_text = "\n".join([f"• <b>{html.escape(it['title'])}:</b> {html.escape(it['url'])}" for it in invite_items])
    invite_msg_id = 0

    if invite_items:
        tpl = state.get("invite_message_text") or DEFAULT_INVITE_MSG
        try:
            dm_text = tpl.format(
                order_id=html.escape(order_id),
                plan_name=html.escape(plan_name),
                duration_days=duration_days,
                expires_at=fmt_ts(expires_at),
                invite_link=links_text,
                link_expiry_min=link_expiry_min,
                msg_delete_sec=msg_delete_sec,
            )
        except Exception:
            dm_text = (
                f"{em['check']} <b>{html.escape(source_label)}</b>\n\n"
                f"<b>Plan:</b> {html.escape(plan_name)} ({duration_days} days)\n"
                f"<b>Expires On:</b> {fmt_ts(expires_at)}\n\n"
                f"{links_text}\n\n"
                f"<i>Link {link_expiry_min} min mein expire hoga aur yeh message {msg_delete_sec} sec baad delete ho jayega.</i>"
            )
        kb_rows = [[InlineKeyboardButton(f"Join {it['title'][:22]}", url=it["url"])] for it in invite_items[:4]]
        kb_rows.append([make_styled_button("My Plan / Referral", "my_sub_check", "primary")])
        try:
            sent = await safe_send_message(bot, chat_id, dm_text, reply_markup=InlineKeyboardMarkup(kb_rows))
            invite_msg_id = sent.message_id if sent else 0
        except Exception as e:
            logger.error(f"Could not DM invite link to {chat_id}: {e}")
    else:
        try:
            await safe_send_message(
                bot,
                chat_id,
                f"{em['check']} <b>{html.escape(source_label)}!</b>\n\n"
                f"<b>Order ID:</b> <code>{html.escape(order_id)}</code>\n"
                f"<b>Plan:</b> {html.escape(plan_name)} ({duration_days} days)\n"
                f"<b>Expires On:</b> {fmt_ts(expires_at)}\n\n"
                "Admin will send your invite link shortly.",
            )
        except Exception:
            pass

    # Save subscriber with all channel links for full multi-channel cleanup
    subs[uid_key] = {
        "user_id": user_id,
        "chat_id": chat_id,
        "full_name": full_name,
        "username": username,
        "plan_id": slot.get("id") or "",
        "plan_name": plan_name,
        "duration_days": duration_days,
        "price_paid": price_paid,
        "coupon_used": coupon_code,
        "order_id": order_id,
        "started_at": now,
        "expires_at": expires_at,
        "invite_links": invite_items,
        "invite_link": invite_items[0]["url"] if invite_items else "",
        "invite_msg_id": invite_msg_id,
        "invite_expires_at": invite_expires_at,
        "invite_msg_delete_at": now + msg_delete_sec,
        "invite_deleted": False,
        "invite_revoked": False,
        "reminder_sent": False,
        "status": "active",
    }

    # Increment coupon usage
    if coupon_code:
        c_obj = (state.get("coupons") or {}).get(coupon_code.upper())
        if isinstance(c_obj, dict):
            c_obj["used"] = int(c_obj.get("used") or 0) + 1

    # Record payment for Revenue Analytics
    state.setdefault("payments_log", []).append(
        {
            "order_id": order_id,
            "user_id": user_id,
            "plan_name": plan_name,
            "amount": price_paid,
            "coupon": coupon_code,
            "ts": now,
        }
    )

    # Track pending URL message deletions & revocations
    if invite_items or invite_msg_id:
        cleanups = state.setdefault("pending_url_cleanups", [])
        cleanups.append(
            {
                "user_id": user_id,
                "chat_id": chat_id,
                "message_id": invite_msg_id,
                "invite_links": [{"channel_id": it["channel_id"], "url": it["url"]} for it in invite_items],
                "delete_at": now + msg_delete_sec,
                "revoke_at": invite_expires_at,
                "deleted": False,
                "revoked": False,
            }
        )

    # Referral bonus days reward on first approved purchase
    bonus_days = int(settings.get("referral_bonus_days") or 0)
    if settings.get("referral_enabled", True) and bonus_days > 0:
        ku = (state.get("known_users") or {}).get(uid_key)
        if isinstance(ku, dict) and ku.get("referred_by") and not ku.get("ref_rewarded"):
            ref_id_str = str(ku["referred_by"])
            ku["ref_rewarded"] = True
            refs = state.setdefault("referrals", {})
            refs[ref_id_str] = int(refs.get(ref_id_str) or 0) + 1
            ref_sub = subs.get(ref_id_str)
            if isinstance(ref_sub, dict):
                base = max(now, float(ref_sub.get("expires_at", now)))
                ref_sub["expires_at"] = base + bonus_days * 86400
                ref_sub["status"] = "active"
                ref_sub["reminder_sent"] = False
            try:
                await safe_send_message(
                    bot,
                    int(ref_id_str),
                    f"{em['crown']} <b>REFERRAL REWARD!</b>\n\n"
                    f"Aapke referral friend ne plan buy kiya hai.\n"
                    f"Aapko <b>+{bonus_days} bonus days</b> free mil gaye hain!",
                )
            except Exception:
                pass

    save_state(state)
    urls = [it["url"] for it in invite_items]
    return bool(urls), urls, "; ".join(errors)


async def run_expiry_and_cleanup_sweep(bot, force_notify_admin_chat: int | None = None) -> dict:
    state = load_state()
    settings = get_settings(state)
    em = get_emoji_pack(state)
    now = time.time()
    changed = False

    stats = {
        "urls_deleted": 0,
        "links_revoked": 0,
        "reminders_sent": 0,
        "members_kicked": 0,
        "expired_marked": 0,
    }

    auto_kick = bool(settings.get("auto_kick_enabled", True))
    auto_revoke = bool(settings.get("auto_revoke_invite_enabled", True))
    send_reminders = bool(settings.get("expiry_reminder_enabled", True))
    reminder_sec = max(1, int(settings.get("reminder_before_hours", 24))) * 3600
    all_channels = get_active_channels(state)
    admin_cid = get_target_admin_chat_id(state)

    # 1. Auto-delete expired invite URL messages & revoke links across all channels
    remaining_cleanups = []
    for item in state.get("pending_url_cleanups") or []:
        if not isinstance(item, dict):
            continue
        item_deleted = bool(item.get("deleted"))
        item_revoked = bool(item.get("revoked"))
        if not item_deleted and item.get("message_id") and now >= float(item.get("delete_at", 0)):
            ok = await delete_message_safely(bot, int(item.get("chat_id", 0)), int(item["message_id"]))
            item["deleted"] = True
            item_deleted = True
            changed = True
            if ok:
                stats["urls_deleted"] += 1
            sub_ref = (state.get("subscribers") or {}).get(str(item.get("user_id")))
            if isinstance(sub_ref, dict):
                sub_ref["invite_deleted"] = True

        if auto_revoke and not item_revoked and now >= float(item.get("revoke_at", 0)):
            for ln in item.get("invite_links") or []:
                if isinstance(ln, dict) and ln.get("url"):
                    ok = await revoke_invite_safely(bot, ln.get("channel_id"), str(ln["url"]))
                    if ok:
                        stats["links_revoked"] += 1
            if item.get("invite_link"):
                ok = await revoke_invite_safely(bot, item.get("channel_id"), str(item["invite_link"]))
                if ok:
                    stats["links_revoked"] += 1
            item["revoked"] = True
            item_revoked = True
            changed = True
            sub_ref = (state.get("subscribers") or {}).get(str(item.get("user_id")))
            if isinstance(sub_ref, dict):
                sub_ref["invite_revoked"] = True

        if not item_deleted or (auto_revoke and not item_revoked):
            remaining_cleanups.append(item)

    if len(remaining_cleanups) != len(state.get("pending_url_cleanups") or []):
        state["pending_url_cleanups"] = remaining_cleanups
        changed = True

    # 2. Check active subscribers for reminder or expiry auto-kick across ALL VIP channels
    renew_kb = InlineKeyboardMarkup([[make_styled_button("Renew Subscription", "go_back", "success")]])

    for uid_str, sub in list((state.get("subscribers") or {}).items()):
        if not isinstance(sub, dict) or sub.get("status") != "active":
            continue
        expires_at = float(sub.get("expires_at", 0))
        uid = int(sub.get("user_id", uid_str))
        u_chat_id = int(sub.get("chat_id", uid))
        plan_name = str(sub.get("plan_name") or "VIP Plan")
        full_name = str(sub.get("full_name") or f"User {uid}")

        if send_reminders and not sub.get("reminder_sent") and expires_at > now and (expires_at - now) <= reminder_sec:
            rem_tpl = state.get("expiry_reminder_text") or DEFAULT_REMINDER_MSG
            try:
                rem_text = rem_tpl.format(plan_name=html.escape(plan_name), expires_at=fmt_ts(expires_at), remaining=fmt_remaining(expires_at))
            except Exception:
                rem_text = f"{em['timer']} <b>SUBSCRIPTION EXPIRING SOON</b>\n\n{html.escape(plan_name)} expires on {fmt_ts(expires_at)}."
            try:
                await safe_send_message(bot, u_chat_id, rem_text, reply_markup=renew_kb)
                stats["reminders_sent"] += 1
            except Exception:
                pass
            sub["reminder_sent"] = True
            changed = True

        if now >= expires_at:
            sub["status"] = "expired"
            changed = True
            stats["expired_marked"] += 1

            if auto_revoke and not sub.get("invite_revoked"):
                for ln in sub.get("invite_links") or []:
                    if isinstance(ln, dict) and ln.get("url"):
                        await revoke_invite_safely(bot, ln.get("channel_id"), str(ln["url"]))
                        stats["links_revoked"] += 1
                sub["invite_revoked"] = True

            if sub.get("invite_msg_id") and not sub.get("invite_deleted"):
                await delete_message_safely(bot, u_chat_id, int(sub["invite_msg_id"]))
                sub["invite_deleted"] = True
                stats["urls_deleted"] += 1

            removed_channels = 0
            if auto_kick:
                target_chs = list(all_channels)
                for ln in sub.get("invite_links") or []:
                    cid = ln.get("channel_id")
                    if cid and all(str(c.get("chat_id")) != str(cid) for c in target_chs):
                        target_chs.append({"chat_id": cid})
                for ch in target_chs:
                    kicked, _ = await kick_member_from_channel(bot, ch.get("chat_id"), uid)
                    if kicked:
                        removed_channels += 1
                if removed_channels > 0:
                    sub["status"] = "kicked"
                    stats["members_kicked"] += 1

            exp_tpl = state.get("expired_kick_text") or DEFAULT_EXPIRED_MSG
            try:
                exp_text = exp_tpl.format(plan_name=html.escape(plan_name), expires_at=fmt_ts(expires_at))
            except Exception:
                exp_text = f"{em['complain']} <b>SUBSCRIPTION EXPIRED</b>\n\n{html.escape(plan_name)} expire ho chuka hai."
            try:
                await safe_send_message(bot, u_chat_id, exp_text, reply_markup=renew_kb)
            except Exception:
                pass

            if admin_cid != 0:
                try:
                    await safe_send_message(
                        bot,
                        admin_cid,
                        f"{em['timer']} <b>SUBSCRIPTION EXPIRED</b>\n\n"
                        f"User: {html.escape(full_name)} (<code>{uid}</code>)\n"
                        f"Plan: {html.escape(plan_name)}\n"
                        f"Removed from: <b>{removed_channels} channel(s)</b>",
                    )
                except Exception:
                    pass

    if changed:
        save_state(state)

    if force_notify_admin_chat:
        await safe_send_message(
            bot,
            force_notify_admin_chat,
            f"{em['check']} <b>Expiry Sweep Completed</b>\n\n"
            f"Invite URLs deleted: <b>{stats['urls_deleted']}</b>\n"
            f"Invite links revoked: <b>{stats['links_revoked']}</b>\n"
            f"Reminders sent: <b>{stats['reminders_sent']}</b>\n"
            f"Members expired: <b>{stats['expired_marked']}</b>\n"
            f"Auto-removed: <b>{stats['members_kicked']}</b>",
        )
    return stats


async def _background_expiry_loop(application: Application) -> None:
    await asyncio.sleep(5)
    while True:
        try:
            state = load_state()
            settings = get_settings(state)
            interval = max(15, int(settings.get("expiry_check_interval_seconds") or 60))
            await run_expiry_and_cleanup_sweep(application.bot)
        except Exception as e:
            logger.error(f"Expiry sweep error: {e}")
            interval = 60
        await asyncio.sleep(interval)


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path in ("/", "/health"):
            body = b'{"status":"ok","bot":"all-in-one-active"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format: str, *args) -> None:
        return


def _self_ping_loop(base_url: str, interval: int) -> None:
    url = f"{base_url}/health"
    while True:
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                logger.debug(f"Keep-alive ping: {resp.status}")
        except Exception as e:
            logger.debug(f"Keep-alive skipped: {e}")
        threading.Event().wait(max(60, interval))


def start_24x7_server(port: int) -> None:
    server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    logger.info(f"24/7 HTTP server running on port {port}...")
    if RENDER_EXTERNAL_URL:
        threading.Thread(target=_self_ping_loop, args=(RENDER_EXTERNAL_URL, KEEP_ALIVE_INTERVAL), daemon=True).start()


def make_styled_button(
    text: str,
    callback_data: str,
    style: str | None = None,
    custom_emoji_id: str | None = None,
) -> InlineKeyboardButton:
    clean_text = text.strip()
    kwargs: dict = {}
    if style in ("primary", "success", "danger"):
        kwargs["style"] = style
    eid = str(custom_emoji_id).strip() if custom_emoji_id is not None else ""
    if eid.isdigit():
        kwargs["icon_custom_emoji_id"] = eid
    if kwargs:
        try:
            return InlineKeyboardButton(text=clean_text, callback_data=callback_data, api_kwargs=kwargs)
        except Exception:
            pass
    return InlineKeyboardButton(text=clean_text, callback_data=callback_data)


def build_plan_buttons(state: dict) -> InlineKeyboardMarkup:
    slots = state.get("slots") or DEFAULT_SLOTS
    pe = state.get("premium_emojis") or DEFAULT_PREMIUM_EMOJIS
    rows = []
    for idx, slot in enumerate(slots):
        if not slot.get("enabled", True):
            continue
        b_name = str(slot.get("button_name") or slot.get("label") or f"Plan {idx + 1}").strip()
        price = int(slot.get("price") or 150)
        rows.append(
            [
                make_styled_button(
                    text=f"{b_name} — ₹{price}",
                    callback_data=f"slot_pick:{idx}",
                    style=slot.get("style"),
                    custom_emoji_id=PREMIUM_EMOJI_IDS[idx % len(PREMIUM_EMOJI_IDS)],
                )
            ]
        )
    rows.append(
        [
            make_styled_button("My Plan / Refer", "my_sub_check", "success", custom_emoji_id=pe.get("timer")),
            make_styled_button("Complain", "user_complain", "danger", custom_emoji_id=pe.get("complain")),
        ]
    )
    rows.append([make_styled_button("Guide / How to Use", "how_to_use", "primary", custom_emoji_id=pe.get("guide"))])
    return InlineKeyboardMarkup(rows)


def build_plan_checkout_buttons(slot_idx: int, price: int, style: str | None, state: dict, coupon_code: str = "") -> InlineKeyboardMarkup:
    settings = get_settings(state)
    rows = [
        [
            make_styled_button(
                text=f"Payment ₹{price}",
                callback_data=f"pay_slot:{slot_idx}",
                style=style if style in ("primary", "success", "danger") else "success",
            )
        ]
    ]
    if settings.get("coupons_enabled", True):
        c_label = f"Coupon: {coupon_code} (Change)" if coupon_code else "Apply Promo / Coupon"
        rows.append([make_styled_button(c_label, f"apply_coupon:{slot_idx}", "primary")])
    rows.append([make_styled_button("Back", "go_back", "danger")])
    return InlineKeyboardMarkup(rows)


def build_qr_back_check_keyboard(order_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[
            make_styled_button("Back", "go_back", "danger"),
            make_styled_button("Check Payment", f"check_pay:{order_id}", "success"),
        ]]
    )


def get_qr_media(state: dict, slot: dict, amount: int, order_id: str) -> str:
    custom_qr = (slot.get("qr") or state.get("global_qr") or DEFAULT_QR_URL or "").strip()
    if custom_qr:
        return custom_qr
    if UPI_ID:
        upi_uri = (
            f"upi://pay?pa={urllib.parse.quote(UPI_ID)}"
            f"&pn={urllib.parse.quote(UPI_NAME)}"
            f"&am={amount}&cu=INR&tn={urllib.parse.quote(order_id)}"
        )
        return "https://api.qrserver.com/v1/create-qr-code/?size=400x400&data=" + urllib.parse.quote(upi_uri)
    payload = f"ORDER:{order_id}|AMOUNT:INR {amount}"
    return "https://api.qrserver.com/v1/create-qr-code/?size=400x400&data=" + urllib.parse.quote(payload)


async def send_three_random_photos_group(target_message) -> list[int]:
    chosen = random.sample(PHOTO_FILES, k=min(3, len(PHOTO_FILES)))
    urls = [f"{RAW_BASE}/{fname}" for fname in chosen]
    sent_ids: list[int] = []
    media = [InputMediaPhoto(media=u) for u in urls]
    try:
        msgs = await target_message.reply_media_group(media=media)
        sent_ids.extend([m.message_id for m in msgs if m and m.message_id])
    except Exception:
        for u in urls:
            try:
                m = await target_message.reply_photo(photo=u)
                if m and m.message_id:
                    sent_ids.append(m.message_id)
            except Exception:
                pass
    return sent_ids


async def send_slot_custom_or_default_media(target_message, slot: dict, em: dict[str, str]) -> list[int]:
    m_type = (slot.get("media_type") or "").strip().lower()
    m_val = (slot.get("media_value") or "").strip()
    if m_type == "video" and m_val:
        try:
            msg = await target_message.reply_video(video=m_val, caption=f"{em['fire']} <b>Plan Video</b>", parse_mode="HTML")
            return [msg.message_id] if msg and msg.message_id else []
        except Exception:
            pass
    elif m_type == "photo" and m_val:
        try:
            msg = await target_message.reply_photo(photo=m_val, caption=f"{em['star']} <b>Plan Photo</b>", parse_mode="HTML")
            return [msg.message_id] if msg and msg.message_id else []
        except Exception:
            pass
    return await send_three_random_photos_group(target_message)


async def send_start_screen(target_message, user, chat_id: int, context: ContextTypes.DEFAULT_TYPE | None = None) -> None:
    state = load_state()
    if is_user_banned(user.id, state):
        await safe_reply_text(target_message, "Aapka account bot se restricted hai.")
        return
    settings = get_settings(state)
    if settings.get("maintenance_mode", False) and not is_authorized_admin(user.id, state):
        await safe_reply_text(target_message, state.get("maintenance_message") or DEFAULT_MAINTENANCE_MSG)
        return
    if context is not None:
        ok = await check_force_join_ok(context.bot, user.id, state)
        if not ok:
            await send_force_join_prompt(target_message, state)
            return

    em = get_emoji_pack(state)
    delete_delay = max(15, int(settings.get("media_auto_delete_seconds") or AUTO_DELETE_SECONDS))
    safe_name = html.escape(user.first_name or "User")
    mention = f'<a href="tg://user?id={user.id}">{safe_name}</a>'
    username = f"@{html.escape(user.username)}" if user.username else "Not set"

    tracked_ids = await send_three_random_photos_group(target_message)
    tpl = state.get("welcome_text") or DEFAULT_WELCOME_TEXT
    try:
        body_text = tpl.format(
            mention=mention,
            username=username,
            chat_id=chat_id,
            name=safe_name,
            em_sparkle=em["sparkle"],
            em_user=em["user"],
            em_globe=em["globe"],
            em_id=em["id"],
            em_star=em["star"],
            em_fire=em["fire"],
            em_crown=em["crown"],
        )
    except Exception:
        body_text = f"{em['sparkle']} <b>WELCOME, {mention}!</b>\nApna subscription plan chunein:"

    menu_msg = await safe_reply_text(target_message, body_text, reply_markup=build_plan_buttons(state))
    if menu_msg and menu_msg.message_id:
        tracked_ids.append(menu_msg.message_id)
    if context is not None and tracked_ids:
        schedule_auto_delete(context, chat_id, tracked_ids, delete_delay)


def build_admin_home_text_and_kb(state: dict) -> tuple[str, InlineKeyboardMarkup]:
    em = get_emoji_pack(state)
    settings = get_settings(state)
    active_chs = get_active_channels(state)
    subs = state.get("subscribers") or {}
    active_count = sum(1 for s in subs.values() if isinstance(s, dict) and s.get("status") == "active")
    total_rev = sum(int(p.get("amount") or 0) for p in (state.get("payments_log") or []))
    known_count = len(state.get("known_users") or {})
    pending_orders = sum(1 for o in (state.get("orders") or {}).values() if isinstance(o, dict) and o.get("status") == "pending")
    maint = "ON" if settings.get("maintenance_mode") else "OFF"

    lines = [
        f"{em['admin']} <b>ALL-IN-ONE ADMIN PANEL</b> {em['crown']}",
        f"{em['globe']} <b>Active Channels:</b> {len(active_chs)} | <b>Users:</b> {known_count}",
        f"{em['user']} <b>Active Members:</b> {active_count} | <b>Pending Orders:</b> {pending_orders}",
        f"{em['money']} <b>Total Revenue:</b> ₹{total_rev} | <b>Coupons:</b> {len(state.get('coupons') or {})}",
        f"{em['timer']} <b>URL Delete:</b> {settings['invite_msg_delete_seconds']}s | <b>Link Expiry:</b> {settings['invite_link_expiry_minutes']}m",
        f"{em['check']} <b>Auto-Kick:</b> {'ON' if settings['auto_kick_enabled'] else 'OFF'} | <b>Maintenance:</b> {maint}",
    ]
    kb = InlineKeyboardMarkup(
        [
            [
                make_styled_button("Plans & Prices", "adm_menu:plans", "success"),
                make_styled_button("Subscribers", "adm_subs:0", "primary"),
            ],
            [
                make_styled_button("Pending Orders", "adm_orders", "primary"),
                make_styled_button("Add Member", "adm_menu:add_sub", "success"),
            ],
            [
                make_styled_button("Multi-Channels", "adm_menu:channels", "primary"),
                make_styled_button("Timers & Rules", "adm_menu:timers", "danger"),
            ],
            [
                make_styled_button("Coupons / Promo", "adm_menu:coupons", "success"),
                make_styled_button("Broadcast All", "adm_menu:broadcast", "primary"),
            ],
            [
                make_styled_button("Analytics", "adm_analytics", "primary"),
                make_styled_button("Force-Join", "adm_menu:force_join", "primary"),
            ],
            [
                make_styled_button("Ban / Unban", "adm_menu:ban", "danger"),
                make_styled_button(f"Maintenance: {maint}", "adm_toggle:maintenance_mode", "danger" if maint == "ON" else "success"),
            ],
            [
                make_styled_button("Change QR", "adm_menu:qr", "primary"),
                make_styled_button("Change Texts", "adm_menu:txt", "danger"),
            ],
            [
                make_styled_button("Run Expiry Now", "adm_run_sweep", "success"),
                make_styled_button("Backup JSON", "adm_backup", "primary"),
            ],
            [
                make_styled_button("Admin Chat ID", "adm_menu:chat_id", "primary"),
                make_styled_button("Reset Defaults", "adm_reset", "danger"),
            ],
        ]
    )
    return "\n".join(lines), kb


def build_slot_number_keyboard(action_prefix: str, state: dict | None = None, include_extra_texts: bool = False) -> InlineKeyboardMarkup:
    slots = (state or {}).get("slots") or DEFAULT_SLOTS
    rows = []
    for idx, s in enumerate(slots):
        b_name = str(s.get("button_name") or f"Plan {idx + 1}").strip()
        rows.append(
            [
                make_styled_button(
                    text=f"{b_name} (₹{s.get('price', 0)} / {s.get('duration_days', 0)}d)",
                    callback_data=f"{action_prefix}:{idx}",
                    style=s.get("style") or "primary",
                )
            ]
        )
    if include_extra_texts:
        rows.append([make_styled_button("Welcome Text", "set_txt:welcome", "success")])
        rows.append([make_styled_button("Guide Text", "set_txt:guide", "primary")])
        rows.append([make_styled_button("Invite URL DM", "set_txt:invite", "success")])
        rows.append([make_styled_button("Reminder DM", "set_txt:reminder", "primary")])
        rows.append([make_styled_button("Expired / Kick DM", "set_txt:expired", "danger")])
        rows.append([make_styled_button("Maintenance Msg", "set_txt:maintenance", "danger")])
    rows.append([make_styled_button("Back to Admin", "adm_home", "danger")])
    return InlineKeyboardMarkup(rows)


def build_plan_detail_admin_kb(idx: int, slot: dict) -> InlineKeyboardMarkup:
    toggle_label = "Disable Plan" if slot.get("enabled", True) else "Enable Plan"
    return InlineKeyboardMarkup(
        [
            [make_styled_button("Edit Price", f"set_price_slot:{idx}", "primary"), make_styled_button("Edit Days", f"set_days_slot:{idx}", "success")],
            [make_styled_button("Edit Name", f"set_btn:{idx}", "primary"), make_styled_button("Button Color", f"set_color_slot:{idx}", "primary")],
            [make_styled_button("Edit Text", f"set_txt:{idx}", "primary"), make_styled_button("Edit QR", f"set_qr:{idx}", "primary")],
            [make_styled_button("Upload Media", f"set_media:{idx}", "success"), make_styled_button(toggle_label, f"toggle_plan:{idx}", "danger" if slot.get("enabled", True) else "success")],
            [make_styled_button("Back to Plans", "adm_menu:plans", "danger")],
        ]
    )


def build_timers_admin_kb(settings: dict) -> InlineKeyboardMarkup:
    ak = "ON" if settings.get("auto_kick_enabled", True) else "OFF"
    ar = "ON" if settings.get("auto_revoke_invite_enabled", True) else "OFF"
    er = "ON" if settings.get("expiry_reminder_enabled", True) else "OFF"
    ce = "ON" if settings.get("coupons_enabled", True) else "OFF"
    re_on = "ON" if settings.get("referral_enabled", True) else "OFF"
    return InlineKeyboardMarkup(
        [
            [make_styled_button("Media Delete (sec)", "adm_tset:media_auto_delete_seconds", "primary"), make_styled_button("URL Msg Delete (sec)", "adm_tset:invite_msg_delete_seconds", "danger")],
            [make_styled_button("Link Expiry (min)", "adm_tset:invite_link_expiry_minutes", "primary"), make_styled_button("Reminder (hrs)", "adm_tset:reminder_before_hours", "primary")],
            [make_styled_button("Check Loop (sec)", "adm_tset:expiry_check_interval_seconds", "primary"), make_styled_button("Ref Bonus (days)", "adm_tset:referral_bonus_days", "success")],
            [make_styled_button(f"Auto-Kick: {ak}", "adm_toggle:auto_kick_enabled", "success" if ak == "ON" else "danger"), make_styled_button(f"Auto-Revoke: {ar}", "adm_toggle:auto_revoke_invite_enabled", "success" if ar == "ON" else "danger")],
            [make_styled_button(f"Reminders: {er}", "adm_toggle:expiry_reminder_enabled", "success" if er == "ON" else "danger"), make_styled_button(f"Coupons: {ce}", "adm_toggle:coupons_enabled", "success" if ce == "ON" else "danger")],
            [make_styled_button(f"Referrals: {re_on}", "adm_toggle:referral_enabled", "success" if re_on == "ON" else "danger")],
            [make_styled_button("Back to Admin", "adm_home", "danger")],
        ]
    )


async def send_my_sub_status(bot, target_message, user_id: int, state: dict) -> None:
    em = get_emoji_pack(state)
    settings = get_settings(state)
    sub = (state.get("subscribers") or {}).get(str(user_id))
    ref_count = int((state.get("referrals") or {}).get(str(user_id)) or 0)
    try:
        me = await bot.get_me()
        ref_link = f"https://t.me/{me.username}?start=ref_{user_id}"
    except Exception:
        ref_link = f"ref_{user_id}"

    ref_section = ""
    if settings.get("referral_enabled", True):
        ref_section = (
            f"\n\n{em['crown']} <b>REFER & EARN (+{settings.get('referral_bonus_days', 2)} days/invite)</b>\n"
            f"Total Referrals: <b>{ref_count}</b>\n"
            f"Your Link: <code>{html.escape(ref_link)}</code>"
        )

    if not isinstance(sub, dict):
        await safe_reply_text(
            target_message,
            f"{em['box']} Aapka abhi koi active subscription nahi hai.{ref_section}",
            reply_markup=InlineKeyboardMarkup([[make_styled_button("View Plans", "go_back", "primary")]]),
        )
        return
    status = str(sub.get("status") or "expired").upper()
    rem = fmt_remaining(float(sub.get("expires_at", 0)))
    text = (
        f"{em['timer']} <b>MY SUBSCRIPTION STATUS</b>\n\n"
        f"<b>Plan:</b> {html.escape(str(sub.get('plan_name')))} ({sub.get('duration_days')} days)\n"
        f"<b>Status:</b> {status}\n"
        f"<b>Time Left:</b> {rem}\n"
        f"<b>Expires On:</b> {fmt_ts(sub.get('expires_at', 0))}"
        f"{ref_section}"
    )
    await safe_reply_text(
        target_message,
        text,
        reply_markup=InlineKeyboardMarkup([[make_styled_button("Buy / Renew Plan", "go_back", "success")]]),
    )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not update.effective_chat:
        return
    state = load_state()
    referrer_id = None
    if context.args and context.args[0].startswith("ref_"):
        try:
            referrer_id = int(context.args[0][4:])
        except ValueError:
            pass
    record_known_user(state, update.effective_user, referrer_id)
    save_state(state)
    await send_start_screen(update.message, update.effective_user, update.effective_chat.id, context)


async def mysub_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    await send_my_sub_status(context.bot, update.message, update.effective_user.id, load_state())


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    state = load_state()
    if not is_authorized_admin(update.effective_user.id, state):
        await safe_reply_text(update.message, f"Admin only. Your ID: <code>{update.effective_user.id}</code>")
        return
    context.user_data["adm_pending"] = None
    context.user_data["awaiting_complain"] = False
    text, kb = build_admin_home_text_and_kb(state)
    await safe_reply_text(update.message, text, reply_markup=kb)


async def checkexpiry_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not update.effective_chat:
        return
    state = load_state()
    if not is_authorized_admin(update.effective_user.id, state):
        return
    await run_expiry_and_cleanup_sweep(context.bot, force_notify_admin_chat=update.effective_chat.id)


async def addsub_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    state = load_state()
    if not is_authorized_admin(update.effective_user.id, state):
        return
    args = context.args or []
    if len(args) < 2:
        await safe_reply_text(update.message, "Usage: <code>/addsub USER_ID PLAN_NO</code> (1-5)")
        return
    try:
        uid = int(args[0])
        plan_no = int(args[1]) - 1
        if plan_no < 0 or plan_no > 4:
            raise ValueError()
    except ValueError:
        await safe_reply_text(update.message, "Valid numeric USER_ID and PLAN_NO (1-5) required.")
        return
    slot = state["slots"][plan_no]
    ok, urls, err = await grant_subscription_and_send_link(
        context.bot, uid, uid, f"User {uid}", "Not set", slot, f"ADM{int(time.time())}{uid % 1000}", int(slot.get("price") or 0), "", "Admin Activated"
    )
    if ok:
        await safe_reply_text(update.message, f"✅ User <code>{uid}</code> added. Sent <b>{len(urls)}</b> invite link(s).")
    else:
        await safe_reply_text(update.message, f"⚠️ Saved, invite failed: <code>{html.escape(err)}</code>")


async def run_broadcast_send(bot, admin_chat_id: int, audience: str, text_content: str = "", photo_id: str = "", video_id: str = "") -> None:
    state = load_state()
    sig = str(state.get("broadcast_signature") or "").strip()
    full_text = f"{text_content}\n\n{sig}" if sig and text_content else (text_content or sig)

    known = state.get("known_users") or {}
    subs = state.get("subscribers") or {}
    target_ids: list[int] = []
    if audience == "active":
        target_ids = [int(s["user_id"]) for s in subs.values() if isinstance(s, dict) and s.get("status") == "active"]
    elif audience == "expired":
        for uid_s in known.keys():
            s = subs.get(uid_s)
            if not isinstance(s, dict) or s.get("status") in ("expired", "kicked"):
                target_ids.append(int(uid_s))
    else:
        target_ids = [int(u) for u in known.keys()]

    target_ids = list(dict.fromkeys(target_ids))
    sent_ok = 0
    failed = 0
    for uid in target_ids:
        try:
            if photo_id:
                await bot.send_photo(chat_id=uid, photo=photo_id, caption=full_text or None, parse_mode="HTML")
            elif video_id:
                await bot.send_video(chat_id=uid, video=video_id, caption=full_text or None, parse_mode="HTML")
            else:
                await safe_send_message(bot, uid, full_text)
            sent_ok += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.04)

    await safe_send_message(
        bot,
        admin_chat_id,
        f"✅ <b>Broadcast Finished ({audience.upper()})</b>\nSent: <b>{sent_ok}</b> | Failed/Blocked: <b>{failed}</b>",
    )


async def handle_admin_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> bool:
    if not update.message or not update.effective_user:
        return False
    state = load_state()
    em = get_emoji_pack(state)
    if not is_authorized_admin(update.effective_user.id, state):
        return False

    pending = context.user_data.get("adm_pending")
    if not isinstance(pending, dict):
        return False
    mode = pending.get("mode")
    target = pending.get("target")

    if mode == "broadcast_msg":
        context.user_data["adm_pending"] = None
        await safe_reply_text(update.message, f"Sending broadcast to <b>{target}</b> users...")
        asyncio.create_task(run_broadcast_send(context.bot, update.effective_chat.id, str(target), text_content=text))
        return True

    if mode == "add_channel":
        context.user_data["adm_pending"] = None
        parts = [p.strip() for p in text.split("|", 1)]
        ch_id = parts[0]
        ch_title = parts[1] if len(parts) > 1 and parts[1] else f"VIP Channel {len(state.get('channels') or []) + 1}"
        if not (ch_id.startswith("-100") or ch_id.startswith("@") or ch_id.lstrip("-").isdigit()):
            await safe_reply_text(update.message, "Format: <code>-1001234567890 | Channel Name</code>")
            return True
        chs = state.setdefault("channels", [])
        chs.append({"id": f"ch_{int(time.time())}", "title": ch_title, "chat_id": ch_id, "enabled": True})
        if not state.get("channel_id"):
            state["channel_id"] = ch_id
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Added channel <b>{html.escape(ch_title)}</b> (<code>{html.escape(ch_id)}</code>).")
        return True

    if mode == "add_coupon":
        context.user_data["adm_pending"] = None
        parts = [p.strip() for p in text.split()]
        if len(parts) < 3:
            await safe_reply_text(update.message, "Format: <code>CODE percent|flat VALUE [MAX_USES]</code>\nExample: <code>VIP20 percent 20 50</code>")
            return True
        code = parts[0].upper()
        c_type = "percent" if parts[1].lower().startswith("p") else "flat"
        try:
            val = max(1, int(parts[2]))
            max_uses = max(0, int(parts[3])) if len(parts) >= 4 else 0
        except ValueError:
            await safe_reply_text(update.message, "VALUE and MAX_USES must be numbers.")
            return True
        state.setdefault("coupons", {})[code] = {"code": code, "type": c_type, "value": val, "max_uses": max_uses, "used": 0, "enabled": True}
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Coupon <code>{code}</code> saved ({val}{'%' if c_type == 'percent' else ' INR'} off).")
        return True

    if mode == "ban_uid":
        context.user_data["adm_pending"] = None
        try:
            uid = int(text.strip())
        except ValueError:
            await safe_reply_text(update.message, "Valid numeric User ID bhejein.")
            return True
        banned = state.setdefault("banned_users", [])
        if uid in banned:
            banned.remove(uid)
            msg = f"{em['check']} User <code>{uid}</code> unbanned."
        else:
            banned.append(uid)
            msg = f"{em['check']} User <code>{uid}</code> banned from bot."
        save_state(state)
        await safe_reply_text(update.message, msg)
        return True

    if mode == "fj_set":
        context.user_data["adm_pending"] = None
        parts = [p.strip() for p in text.split("|", 1)]
        settings = state.setdefault("settings", {})
        settings["force_join_channel_id"] = parts[0]
        settings["force_join_channel_url"] = parts[1] if len(parts) > 1 else ""
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Force-Join channel saved: <code>{html.escape(parts[0])}</code>")
        return True

    if mode == "chat_id":
        context.user_data["adm_pending"] = None
        try:
            new_cid = int(text.strip())
            if new_cid == 0:
                raise ValueError()
        except ValueError:
            await safe_reply_text(update.message, "Valid numeric Chat ID likhein.")
            return True
        state["admin_chat_id"] = new_cid
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Admin Chat ID updated: <code>{new_cid}</code>")
        return True

    if mode == "timer_val":
        context.user_data["adm_pending"] = None
        try:
            val = max(0, int(text.strip()))
        except ValueError:
            await safe_reply_text(update.message, "Valid number bhejein.")
            return True
        state.setdefault("settings", {})[str(target)] = val
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Setting <code>{html.escape(str(target))}</code> = <b>{val}</b>")
        return True

    if mode == "add_sub_uid":
        try:
            uid = int(text.strip())
        except ValueError:
            await safe_reply_text(update.message, "Valid numeric Telegram User ID likhein.")
            return True
        context.user_data["adm_pending"] = None
        await safe_reply_text(update.message, f"User <code>{uid}</code> ke liye plan chunein:", reply_markup=build_slot_number_keyboard(f"adm_addsub_plan:{uid}", state))
        return True

    if mode == "extend_days":
        context.user_data["adm_pending"] = None
        try:
            days = max(1, int(text.strip()))
        except ValueError:
            await safe_reply_text(update.message, "Positive days number likhein.")
            return True
        sub = (state.get("subscribers") or {}).get(str(target))
        if isinstance(sub, dict):
            base = max(time.time(), float(sub.get("expires_at", time.time())))
            sub["expires_at"] = base + days * 86400
            sub["status"] = "active"
            sub["reminder_sent"] = False
            save_state(state)
            await safe_reply_text(update.message, f"{em['check']} Extended <code>{target}</code> by <b>+{days}d</b>.")
        return True

    if mode == "price":
        context.user_data["adm_pending"] = None
        try:
            new_price = max(1, int(text.replace("₹", "").replace(",", "").strip()))
        except ValueError:
            await safe_reply_text(update.message, "Valid price likhein.")
            return True
        state["slots"][int(target)]["price"] = new_price
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Price set to <b>₹{new_price}</b>!")
        return True

    if mode == "days":
        context.user_data["adm_pending"] = None
        try:
            new_days = max(1, int(text.strip()))
        except ValueError:
            await safe_reply_text(update.message, "Valid days likhein.")
            return True
        state["slots"][int(target)]["duration_days"] = new_days
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Duration set to <b>{new_days} days</b>!")
        return True

    if mode == "media":
        context.user_data["adm_pending"] = None
        idx = int(target)
        low = text.lower()
        if low in ("clear", "reset", "skip"):
            state["slots"][idx]["media_type"] = ""
            state["slots"][idx]["media_value"] = ""
        elif low.endswith((".mp4", ".mov", ".mkv", ".webm")):
            state["slots"][idx]["media_type"] = "video"
            state["slots"][idx]["media_value"] = text
        else:
            state["slots"][idx]["media_type"] = "photo"
            state["slots"][idx]["media_value"] = text
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Plan media updated!")
        return True

    context.user_data["adm_pending"] = None
    if mode == "qr":
        if target == "global":
            state["global_qr"] = text
        else:
            state["slots"][int(target)]["qr"] = text
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} QR updated.")
        return True

    if mode == "btn":
        state["slots"][int(target)]["button_name"] = text
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Button name updated!")
        return True

    if mode == "txt":
        mapping = {
            "welcome": "welcome_text",
            "guide": "how_to_use_text",
            "invite": "invite_message_text",
            "reminder": "expiry_reminder_text",
            "expired": "expired_kick_text",
            "maintenance": "maintenance_message",
        }
        if target in mapping:
            state[mapping[target]] = text
        else:
            state["slots"][int(target)]["text"] = text
        save_state(state)
        await safe_reply_text(update.message, f"{em['check']} Text updated!")
        return True
    return False


async def handle_user_text_inputs(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> bool:
    if not update.message or not update.effective_user or not update.effective_chat:
        return False
    state = load_state()
    if is_user_banned(update.effective_user.id, state):
        return True

    # Coupon checkout input
    coupon_slot = context.user_data.get("awaiting_coupon_slot")
    if coupon_slot is not None:
        context.user_data["awaiting_coupon_slot"] = None
        idx = max(0, min(4, int(coupon_slot)))
        slot = state["slots"][idx]
        base_price = int(slot.get("price") or 150)
        ok, final_price, msg = apply_coupon_discount(state, text, base_price)
        if ok:
            code = text.strip().upper()
            context.user_data["applied_coupon"] = {"slot_idx": idx, "code": code, "price": final_price}
            await safe_reply_text(
                update.message,
                f"✅ <b>{html.escape(msg)}</b>\nNew Price: <b>₹{final_price}</b> (was ₹{base_price})",
                reply_markup=build_plan_checkout_buttons(idx, final_price, slot.get("style"), state, code),
            )
        else:
            await safe_reply_text(
                update.message,
                f"❌ {html.escape(msg)}",
                reply_markup=build_plan_checkout_buttons(idx, base_price, slot.get("style"), state),
            )
        return True

    if context.user_data.get("awaiting_complain"):
        context.user_data["awaiting_complain"] = False
        em = get_emoji_pack(state)
        target_admin = get_target_admin_chat_id(state)
        user = update.effective_user
        if target_admin != 0:
            alert = (
                f"{em['complain']} <b>NEW USER COMPLAIN</b>\n\n"
                f"<b>User:</b> {html.escape(user.full_name or 'User')} (<code>{user.id}</code>)\n"
                f"<b>Message:</b>\n{html.escape(text)}"
            )
            try:
                await safe_send_message(context.bot, target_admin, alert)
            except Exception:
                pass
        await safe_reply_text(
            update.message,
            f"{em['check']} <b>Aapki complain admin ko bhej di gayi hai!</b>",
            reply_markup=InlineKeyboardMarkup([[make_styled_button("Back to Menu", "go_back", "primary")]]),
        )
        return True
    return False


async def handle_admin_photo_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not update.message.photo:
        return
    state = load_state()
    if not is_authorized_admin(update.effective_user.id, state):
        return
    pending = context.user_data.get("adm_pending")
    if not isinstance(pending, dict):
        return
    mode, target = pending.get("mode"), pending.get("target")
    file_id = update.message.photo[-1].file_id
    context.user_data["adm_pending"] = None
    if mode == "broadcast_msg":
        await safe_reply_text(update.message, f"Sending photo broadcast to <b>{target}</b>...")
        asyncio.create_task(run_broadcast_send(context.bot, update.effective_chat.id, str(target), text_content=update.message.caption or "", photo_id=file_id))
    elif mode == "media":
        state["slots"][int(target)]["media_type"] = "photo"
        state["slots"][int(target)]["media_value"] = file_id
        save_state(state)
        await safe_reply_text(update.message, "✅ Plan photo saved!")
    elif mode == "qr":
        if target == "global":
            state["global_qr"] = file_id
        else:
            state["slots"][int(target)]["qr"] = file_id
        save_state(state)
        await safe_reply_text(update.message, "✅ QR photo saved!")


async def handle_admin_video_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not update.message.video:
        return
    state = load_state()
    if not is_authorized_admin(update.effective_user.id, state):
        return
    pending = context.user_data.get("adm_pending")
    if not isinstance(pending, dict):
        return
    mode, target = pending.get("mode"), pending.get("target")
    file_id = update.message.video.file_id
    context.user_data["adm_pending"] = None
    if mode == "broadcast_msg":
        await safe_reply_text(update.message, f"Sending video broadcast to <b>{target}</b>...")
        asyncio.create_task(run_broadcast_send(context.bot, update.effective_chat.id, str(target), text_content=update.message.caption or "", video_id=file_id))
    elif mode == "media":
        state["slots"][int(target)]["media_type"] = "video"
        state["slots"][int(target)]["media_value"] = file_id
        save_state(state)
        await safe_reply_text(update.message, "✅ Plan video saved!")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    text = update.message.text.strip()
    if not text:
        return
    if await handle_admin_text_input(update, context, text):
        return
    await handle_user_text_inputs(update, context, text)


async def on_button_click(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.message or not query.from_user:
        return
    await query.answer()
    data = query.data or ""
    caller = query.from_user
    chat_id = query.message.chat.id

    state = load_state()
    if is_user_banned(caller.id, state):
        await safe_reply_text(query.message, "Aapka account restricted hai.")
        return

    em = get_emoji_pack(state)
    slots = state.get("slots") or DEFAULT_SLOTS
    settings = get_settings(state)

    if data == "verify_fj":
        if await check_force_join_ok(context.bot, caller.id, state):
            await send_start_screen(query.message, caller, chat_id, context)
        else:
            await query.answer("Pehle required channel join karein!", show_alert=True)
        return

    if data == "go_back":
        context.user_data["awaiting_complain"] = False
        context.user_data["awaiting_coupon_slot"] = None
        context.user_data["adm_pending"] = None
        await send_start_screen(query.message, caller, chat_id, context)
        return

    if data == "my_sub_check":
        await send_my_sub_status(context.bot, query.message, caller.id, state)
        return

    if data == "how_to_use":
        await safe_reply_text(
            query.message,
            f"{em['guide']} {state.get('how_to_use_text') or DEFAULT_HOW_TO_USE}",
            reply_markup=InlineKeyboardMarkup([[make_styled_button("Back", "go_back", "primary")]]),
        )
        return

    if data == "user_complain":
        context.user_data["awaiting_complain"] = True
        await safe_reply_text(
            query.message,
            f"{em['complain']} <b>COMPLAIN BOX</b>\nApni problem yahan likh kar bhejein:",
            reply_markup=InlineKeyboardMarkup([[make_styled_button("Cancel / Back", "go_back", "danger")]]),
        )
        return

    if data.startswith("apply_coupon:"):
        idx = max(0, min(4, int(data.split(":", 1)[1])))
        context.user_data["awaiting_coupon_slot"] = idx
        await safe_reply_text(
            query.message,
            "Apna promo/coupon code likh kar bhejein (e.g. <code>WELCOME10</code>):",
            reply_markup=InlineKeyboardMarkup([[make_styled_button("Cancel", f"slot_pick:{idx}", "danger")]]),
        )
        return

    # --- Admin Controls ---
    if data == "adm_home":
        if not is_authorized_admin(caller.id, state):
            return
        context.user_data["adm_pending"] = None
        text, kb = build_admin_home_text_and_kb(state)
        await safe_reply_text(query.message, text, reply_markup=kb)
        return

    if data == "adm_run_sweep":
        if not is_authorized_admin(caller.id, state):
            return
        await run_expiry_and_cleanup_sweep(context.bot, force_notify_admin_chat=chat_id)
        return

    if data == "adm_backup":
        if not is_authorized_admin(caller.id, state):
            return
        raw = json.dumps(state, ensure_ascii=False, indent=2).encode("utf-8")
        bio = io.BytesIO(raw)
        bio.name = f"bot_backup_{int(time.time())}.json"
        await query.message.reply_document(document=bio, caption="Live bot_state.json backup (subscribers, channels, coupons, orders & payments).")
        return

    if data == "adm_analytics":
        if not is_authorized_admin(caller.id, state):
            return
        now = time.time()
        pay_log = state.get("payments_log") or []
        total_rev = sum(int(p.get("amount") or 0) for p in pay_log)
        today_rev = sum(int(p.get("amount") or 0) for p in pay_log if now - float(p.get("ts") or 0) <= 86400)
        month_rev = sum(int(p.get("amount") or 0) for p in pay_log if now - float(p.get("ts") or 0) <= 30 * 86400)
        subs = state.get("subscribers") or {}
        active_n = sum(1 for s in subs.values() if isinstance(s, dict) and s.get("status") == "active")
        expired_n = sum(1 for s in subs.values() if isinstance(s, dict) and s.get("status") in ("expired", "kicked"))
        by_plan: dict[str, int] = {}
        for p in pay_log:
            pn = str(p.get("plan_name") or "Plan")
            by_plan[pn] = by_plan.get(pn, 0) + 1
        plan_lines = "\n".join([f"• {html.escape(k)}: <b>{v} sales</b>" for k, v in by_plan.items()]) or "No sales yet."
        await safe_reply_text(
            query.message,
            f"{em['money']} <b>REVENUE & ANALYTICS</b>\n\n"
            f"Total Revenue: <b>₹{total_rev}</b> ({len(pay_log)} orders)\n"
            f"Last 24h: <b>₹{today_rev}</b> | Last 30d: <b>₹{month_rev}</b>\n"
            f"Known Users: <b>{len(state.get('known_users') or {})}</b>\n"
            f"Active Members: <b>{active_n}</b> | Expired/Removed: <b>{expired_n}</b>\n\n"
            f"<b>Sales by Plan:</b>\n{plan_lines}",
            reply_markup=InlineKeyboardMarkup([[make_styled_button("Back to Admin", "adm_home", "danger")]]),
        )
        return

    if data.startswith("adm_menu:"):
        if not is_authorized_admin(caller.id, state):
            return
        kind = data.split(":", 1)[1]
        if kind == "plans":
            await safe_reply_text(query.message, f"{em['box']} <b>SUBSCRIPTION PLANS</b>", reply_markup=build_slot_number_keyboard("adm_plan", state))
        elif kind == "channels":
            chs = state.get("channels") or []
            lines = [f"{em['globe']} <b>MULTI-CHANNEL MANAGER</b>\n"]
            rows = []
            for idx, c in enumerate(chs):
                st = "ON" if c.get("enabled", True) else "OFF"
                lines.append(f"• <b>{html.escape(str(c.get('title')))}</b> (<code>{html.escape(str(c.get('chat_id') or 'unset'))}</code>) [{st}]")
                rows.append([
                    make_styled_button(f"Toggle {str(c.get('title'))[:14]} [{st}]", f"adm_ch_toggle:{idx}", "success" if st == "ON" else "danger"),
                    make_styled_button("Delete", f"adm_ch_del:{idx}", "danger"),
                ])
            rows.append([make_styled_button("Add New Channel", "adm_ch_add", "success")])
            rows.append([make_styled_button("Test All Channels Rights", "adm_test_channel", "primary")])
            rows.append([make_styled_button("Back to Admin", "adm_home", "danger")])
            await safe_reply_text(query.message, "\n".join(lines), reply_markup=InlineKeyboardMarkup(rows))
        elif kind == "coupons":
            cps = state.get("coupons") or {}
            lines = [f"{em['star']} <b>PROMO / COUPON CODES</b>\n"]
            rows = []
            for code, c in list(cps.items()):
                st = "ON" if c.get("enabled", True) else "OFF"
                val_txt = f"{c.get('value')}%" if c.get("type") == "percent" else f"₹{c.get('value')}"
                lines.append(f"• <code>{code}</code> — {val_txt} off ({c.get('used', 0)}/{c.get('max_uses', 0) or '∞'}) [{st}]")
                rows.append([
                    make_styled_button(f"Toggle {code} [{st}]", f"adm_cp_toggle:{code}", "success" if st == "ON" else "danger"),
                    make_styled_button("Delete", f"adm_cp_del:{code}", "danger"),
                ])
            rows.append([make_styled_button("Add Coupon Code", "adm_cp_add", "success")])
            rows.append([make_styled_button("Back to Admin", "adm_home", "danger")])
            await safe_reply_text(query.message, "\n".join(lines), reply_markup=InlineKeyboardMarkup(rows))
        elif kind == "broadcast":
            await safe_reply_text(
                query.message,
                f"{em['complain']} <b>BROADCAST MESSAGE</b>\nAudience chunein:",
                reply_markup=InlineKeyboardMarkup([
                    [make_styled_button("All Known Users", "adm_bc:all", "primary")],
                    [make_styled_button("Active Subscribers Only", "adm_bc:active", "success")],
                    [make_styled_button("Expired / Non-Members", "adm_bc:expired", "danger")],
                    [make_styled_button("Back to Admin", "adm_home", "danger")],
                ]),
            )
        elif kind == "force_join":
            fj_on = "ON" if settings.get("force_join_enabled") else "OFF"
            await safe_reply_text(
                query.message,
                f"{em['globe']} <b>FORCE-JOIN GATE</b>\n"
                f"Status: <b>{fj_on}</b>\n"
                f"Channel ID: <code>{html.escape(str(settings.get('force_join_channel_id') or 'Not set'))}</code>\n"
                f"Invite URL: {html.escape(str(settings.get('force_join_channel_url') or 'Auto'))}",
                reply_markup=InlineKeyboardMarkup([
                    [make_styled_button(f"Toggle Force-Join: {fj_on}", "adm_toggle:force_join_enabled", "success" if fj_on == "ON" else "danger")],
                    [make_styled_button("Set Required Channel", "adm_fj_set", "primary")],
                    [make_styled_button("Back to Admin", "adm_home", "danger")],
                ]),
            )
        elif kind == "ban":
            b_list = state.get("banned_users") or []
            await safe_reply_text(
                query.message,
                f"{em['complain']} <b>BAN / UNBAN USERS</b>\nBanned IDs ({len(b_list)}): <code>{', '.join(str(x) for x in b_list) or 'None'}</code>",
                reply_markup=InlineKeyboardMarkup([
                    [make_styled_button("Ban / Unban User ID", "adm_ban_prompt", "danger")],
                    [make_styled_button("Back to Admin", "adm_home", "danger")],
                ]),
            )
        elif kind == "add_sub":
            context.user_data["adm_pending"] = {"mode": "add_sub_uid", "target": None}
            await safe_reply_text(query.message, "Numeric <b>Telegram User ID</b> bhejein:")
        elif kind == "timers":
            txt = (
                f"{em['timer']} <b>TIMERS & RULES</b>\n"
                f"Media Delete: <b>{settings['media_auto_delete_seconds']}s</b> | URL Msg Delete: <b>{settings['invite_msg_delete_seconds']}s</b>\n"
                f"Link Expiry: <b>{settings['invite_link_expiry_minutes']}m</b> | Reminder: <b>{settings['reminder_before_hours']}h</b>\n"
                f"Referral Bonus: <b>+{settings['referral_bonus_days']}d</b>"
            )
            await safe_reply_text(query.message, txt, reply_markup=build_timers_admin_kb(settings))
        elif kind == "qr":
            kb = build_slot_number_keyboard("set_qr", state)
            rows = list(kb.inline_keyboard)
            rows.insert(0, [make_styled_button("Global QR", "set_qr:global", "success")])
            await safe_reply_text(query.message, "Kis QR ko change karna hai?", reply_markup=InlineKeyboardMarkup(rows))
        elif kind == "txt":
            await safe_reply_text(query.message, "Kaunsa text change karna hai?", reply_markup=build_slot_number_keyboard("set_txt", state, include_extra_texts=True))
        elif kind == "chat_id":
            context.user_data["adm_pending"] = {"mode": "chat_id", "target": "admin"}
            await safe_reply_text(query.message, f"Current Admin Chat ID: <code>{get_target_admin_chat_id(state)}</code>\nNayi ID bhejein:")
        return

    if data == "adm_ch_add":
        if not is_authorized_admin(caller.id, state):
            return
        context.user_data["adm_pending"] = {"mode": "add_channel", "target": None}
        await safe_reply_text(query.message, "Channel add karne ke liye bhejein:\n<code>-1001234567890 | Channel Name</code>")
        return

    if data.startswith("adm_ch_toggle:"):
        if not is_authorized_admin(caller.id, state):
            return
        idx = int(data.split(":", 1)[1])
        chs = state.get("channels") or []
        if 0 <= idx < len(chs):
            chs[idx]["enabled"] = not bool(chs[idx].get("enabled", True))
            save_state(state)
        await safe_reply_text(query.message, "✅ Channel status toggled. Re-open Multi-Channels to refresh.")
        return

    if data.startswith("adm_ch_del:"):
        if not is_authorized_admin(caller.id, state):
            return
        idx = int(data.split(":", 1)[1])
        chs = state.get("channels") or []
        if 0 <= idx < len(chs):
            removed = chs.pop(idx)
            save_state(state)
            await safe_reply_text(query.message, f"🗑 Removed channel <b>{html.escape(str(removed.get('title')))}</b>.")
        return

    if data == "adm_test_channel":
        if not is_authorized_admin(caller.id, state):
            return
        me = await context.bot.get_me()
        report = [f"{em['check']} <b>Channel Rights Check</b>\n"]
        for ch in get_active_channels(state):
            cid = parse_channel_id(ch.get("chat_id"))
            try:
                mem = await context.bot.get_chat_member(chat_id=cid, user_id=me.id)
                inv = getattr(mem, "can_invite_users", False) or mem.status == "creator"
                ban = getattr(mem, "can_restrict_members", False) or mem.status == "creator"
                report.append(f"• {html.escape(str(ch.get('title')))}: Invite={'YES' if inv else 'NO'} | Ban={'YES' if ban else 'NO'}")
            except Exception as e:
                report.append(f"• {html.escape(str(ch.get('title')))}: Error ({html.escape(str(e)[:60])})")
        await safe_reply_text(query.message, "\n".join(report))
        return

    if data == "adm_cp_add":
        if not is_authorized_admin(caller.id, state):
            return
        context.user_data["adm_pending"] = {"mode": "add_coupon", "target": None}
        await safe_reply_text(query.message, "Send: <code>CODE percent|flat VALUE [MAX_USES]</code>\nExample: <code>SAVE20 percent 20 100</code>")
        return

    if data.startswith("adm_cp_toggle:"):
        if not is_authorized_admin(caller.id, state):
            return
        code = data.split(":", 1)[1]
        c = (state.get("coupons") or {}).get(code)
        if isinstance(c, dict):
            c["enabled"] = not bool(c.get("enabled", True))
            save_state(state)
            await safe_reply_text(query.message, f"✅ Coupon <code>{code}</code> is now <b>{'ON' if c['enabled'] else 'OFF'}</b>.")
        return

    if data.startswith("adm_cp_del:"):
        if not is_authorized_admin(caller.id, state):
            return
        code = data.split(":", 1)[1]
        (state.get("coupons") or {}).pop(code, None)
        save_state(state)
        await safe_reply_text(query.message, f"🗑 Deleted coupon <code>{code}</code>.")
        return

    if data.startswith("adm_bc:"):
        if not is_authorized_admin(caller.id, state):
            return
        aud = data.split(":", 1)[1]
        context.user_data["adm_pending"] = {"mode": "broadcast_msg", "target": aud}
        await safe_reply_text(query.message, f"Audience: <b>{aud.upper()}</b>\nAb text, photo, ya video caption ke sath bhejein:")
        return

    if data == "adm_fj_set":
        if not is_authorized_admin(caller.id, state):
            return
        context.user_data["adm_pending"] = {"mode": "fj_set", "target": None}
        await safe_reply_text(query.message, "Bhejein: <code>@channel_or_-100id | https://t.me/+invite</code>")
        return

    if data == "adm_ban_prompt":
        if not is_authorized_admin(caller.id, state):
            return
        context.user_data["adm_pending"] = {"mode": "ban_uid", "target": None}
        await safe_reply_text(query.message, "Ban ya Unban karne ke liye User ID bhejein:")
        return

    if data.startswith("adm_tset:"):
        if not is_authorized_admin(caller.id, state):
            return
        key = data.split(":", 1)[1]
        context.user_data["adm_pending"] = {"mode": "timer_val", "target": key}
        await safe_reply_text(query.message, f"New value for <code>{key}</code> (current: {settings.get(key)}):")
        return

    if data.startswith("adm_toggle:"):
        if not is_authorized_admin(caller.id, state):
            return
        key = data.split(":", 1)[1]
        cur_val = bool(state.setdefault("settings", {}).get(key, False))
        state["settings"][key] = not cur_val
        save_state(state)
        await safe_reply_text(query.message, f"{em['check']} <code>{key}</code> is now <b>{'ON' if not cur_val else 'OFF'}</b>.")
        return

    if data.startswith("adm_plan:"):
        if not is_authorized_admin(caller.id, state):
            return
        idx = max(0, min(4, int(data.split(":", 1)[1])))
        s = slots[idx]
        await safe_reply_text(
            query.message,
            f"<b>{html.escape(str(s.get('button_name')))}</b>\nDuration: {s.get('duration_days')}d | Price: ₹{s.get('price')}",
            reply_markup=build_plan_detail_admin_kb(idx, s),
        )
        return

    if data.startswith("toggle_plan:"):
        if not is_authorized_admin(caller.id, state):
            return
        idx = max(0, min(4, int(data.split(":", 1)[1])))
        state["slots"][idx]["enabled"] = not bool(state["slots"][idx].get("enabled", True))
        save_state(state)
        await safe_reply_text(query.message, "✅ Plan toggled.", reply_markup=build_plan_detail_admin_kb(idx, state["slots"][idx]))
        return

    if data.startswith(("set_price_slot:", "set_days_slot:", "set_media:", "set_btn:", "set_qr:", "set_txt:")):
        if not is_authorized_admin(caller.id, state):
            return
        prefix, target = data.split(":", 1)
        mode_map = {
            "set_price_slot": ("price", "Naya price likhein:"),
            "set_days_slot": ("days", "Nayi duration (days) likhein:"),
            "set_media": ("media", "Photo/Video/URL bhejein ya clear likhein:"),
            "set_btn": ("btn", "Naya button naam likhein:"),
            "set_qr": ("qr", "Naya QR photo ya URL bhejein:"),
            "set_txt": ("txt", "Naya HTML/Text bhejein:"),
        }
        mode, prompt = mode_map[prefix]
        context.user_data["adm_pending"] = {"mode": mode, "target": target}
        await safe_reply_text(query.message, prompt)
        return

    if data.startswith("set_color_slot:"):
        if not is_authorized_admin(caller.id, state):
            return
        idx = int(data.split(":", 1)[1])
        kb = InlineKeyboardMarkup([
            [make_styled_button("Blue", f"apply_color:{idx}:primary", "primary"), make_styled_button("Green", f"apply_color:{idx}:success", "success")],
            [make_styled_button("Red", f"apply_color:{idx}:danger", "danger"), make_styled_button("Default", f"apply_color:{idx}:default", None)],
        ])
        await safe_reply_text(query.message, "Color chunein:", reply_markup=kb)
        return

    if data.startswith("apply_color:"):
        if not is_authorized_admin(caller.id, state):
            return
        _, idx_s, new_style = data.split(":")
        idx = int(idx_s)
        state["slots"][idx]["style"] = new_style
        save_state(state)
        await safe_reply_text(query.message, f"✅ Color set to {new_style}.", reply_markup=build_plan_detail_admin_kb(idx, state["slots"][idx]))
        return

    if data.startswith("adm_addsub_plan:"):
        if not is_authorized_admin(caller.id, state):
            return
        _, uid_s, idx_s = data.split(":")
        uid, idx = int(uid_s), max(0, min(4, int(idx_s)))
        slot = slots[idx]
        ok, urls, err = await grant_subscription_and_send_link(
            context.bot, uid, uid, f"User {uid}", "Not set", slot, f"ADM{int(time.time())}{uid % 1000}", int(slot.get("price") or 0), "", "Admin Activated"
        )
        await safe_reply_text(query.message, f"✅ Sent {len(urls)} link(s)." if ok else f"Saved, error: {err}")
        return

    if data.startswith("adm_subs:"):
        if not is_authorized_admin(caller.id, state):
            return
        page = max(0, int(data.split(":", 1)[1]))
        subs_list = sorted([s for s in (state.get("subscribers") or {}).values() if isinstance(s, dict)], key=lambda x: float(x.get("expires_at", 0)))
        per_page = 6
        total_pages = max(1, (len(subs_list) + per_page - 1) // per_page)
        page = min(page, total_pages - 1)
        chunk = subs_list[page * per_page : (page + 1) * per_page]
        lines = [f"{em['user']} <b>SUBSCRIBERS ({len(subs_list)})</b>\n"]
        rows = []
        for s in chunk:
            uid = s.get("user_id")
            st = str(s.get("status", "expired")).upper()
            lines.append(f"• <code>{uid}</code> — {html.escape(str(s.get('plan_name')))} [{st} / {fmt_remaining(float(s.get('expires_at', 0)))}]")
            rows.append([make_styled_button(f"Manage {uid} ({st})", f"adm_sub_info:{uid}", "primary" if st == "ACTIVE" else "danger")])
        nav = []
        if page > 0:
            nav.append(make_styled_button("Prev", f"adm_subs:{page - 1}", "primary"))
        if page < total_pages - 1:
            nav.append(make_styled_button("Next", f"adm_subs:{page + 1}", "primary"))
        if nav:
            rows.append(nav)
        rows.append([make_styled_button("Back to Admin", "adm_home", "danger")])
        await safe_reply_text(query.message, "\n".join(lines), reply_markup=InlineKeyboardMarkup(rows))
        return

    if data.startswith("adm_sub_info:"):
        if not is_authorized_admin(caller.id, state):
            return
        uid = data.split(":", 1)[1]
        sub = (state.get("subscribers") or {}).get(uid)
        if not isinstance(sub, dict):
            return
        kb = InlineKeyboardMarkup([
            [make_styled_button("+7d", f"adm_ext:{uid}:7", "success"), make_styled_button("+15d", f"adm_ext:{uid}:15", "success"), make_styled_button("+30d", f"adm_ext:{uid}:30", "success")],
            [make_styled_button("+180d", f"adm_ext:{uid}:180", "primary"), make_styled_button("+365d", f"adm_ext:{uid}:365", "primary"), make_styled_button("Custom", f"adm_ext_custom:{uid}", "primary")],
            [make_styled_button("Kick From All Channels", f"adm_kick:{uid}", "danger")],
            [make_styled_button("Back", "adm_subs:0", "danger")],
        ])
        await safe_reply_text(
            query.message,
            f"<b>User:</b> <code>{uid}</code>\nPlan: {html.escape(str(sub.get('plan_name')))}\nExpires: {fmt_ts(sub.get('expires_at', 0))}",
            reply_markup=kb,
        )
        return

    if data.startswith("adm_ext:"):
        if not is_authorized_admin(caller.id, state):
            return
        _, uid, days_s = data.split(":")
        sub = (state.get("subscribers") or {}).get(uid)
        if isinstance(sub, dict):
            sub["expires_at"] = max(time.time(), float(sub.get("expires_at", time.time()))) + int(days_s) * 86400
            sub["status"] = "active"
            sub["reminder_sent"] = False
            save_state(state)
            await safe_reply_text(query.message, f"✅ Extended <code>{uid}</code> by +{days_s}d.")
        return

    if data.startswith("adm_ext_custom:"):
        if not is_authorized_admin(caller.id, state):
            return
        context.user_data["adm_pending"] = {"mode": "extend_days", "target": data.split(":", 1)[1]}
        await safe_reply_text(query.message, "Days number likhein:")
        return

    if data.startswith("adm_kick:"):
        if not is_authorized_admin(caller.id, state):
            return
        uid_s = data.split(":", 1)[1]
        sub = (state.get("subscribers") or {}).get(uid_s)
        if isinstance(sub, dict):
            kicked_n = 0
            for ch in get_active_channels(state):
                ok, _ = await kick_member_from_channel(context.bot, ch.get("chat_id"), int(uid_s))
                if ok:
                    kicked_n += 1
            for ln in sub.get("invite_links") or []:
                if isinstance(ln, dict) and ln.get("url"):
                    await revoke_invite_safely(context.bot, ln.get("channel_id"), str(ln["url"]))
            if sub.get("invite_msg_id"):
                await delete_message_safely(context.bot, int(sub.get("chat_id", uid_s)), int(sub["invite_msg_id"]))
            sub["status"] = "kicked"
            sub["invite_revoked"] = True
            sub["invite_deleted"] = True
            save_state(state)
            await safe_reply_text(query.message, f"✅ Removed <code>{uid_s}</code> from {kicked_n} channel(s).")
        return

    if data == "adm_orders":
        if not is_authorized_admin(caller.id, state):
            return
        pending_list = [o for o in (state.get("orders") or {}).values() if isinstance(o, dict) and o.get("status") == "pending"]
        if not pending_list:
            await safe_reply_text(query.message, "No pending orders.", reply_markup=InlineKeyboardMarkup([[make_styled_button("Back to Admin", "adm_home", "danger")]]))
            return
        for o in pending_list[:10]:
            oid = o["order_id"]
            await safe_reply_text(
                query.message,
                f"<b>{oid}</b>\nUser: {o.get('full_name')} (<code>{o.get('user_id')}</code>)\nPlan: {o.get('title')} | ₹{o.get('price')} {('(' + o['coupon_code'] + ')') if o.get('coupon_code') else ''}",
                reply_markup=InlineKeyboardMarkup([[make_styled_button("Approve", f"pay_approve:{oid}", "success"), make_styled_button("Reject", f"pay_reject:{oid}", "danger")]]),
            )
        return

    if data == "adm_reset":
        if not is_authorized_admin(caller.id, state):
            return
        fresh = json.loads(json.dumps(DEFAULT_STATE))
        fresh["subscribers"] = state.get("subscribers") or {}
        fresh["known_users"] = state.get("known_users") or {}
        fresh["payments_log"] = state.get("payments_log") or []
        save_state(fresh)
        await safe_reply_text(query.message, "✅ Settings reset (subscribers & analytics preserved).")
        return

    # --- User Checkout Flow ---
    if data.startswith("slot_pick:"):
        idx = max(0, min(4, int(data.split(":", 1)[1])))
        slot = slots[idx]
        if not slot.get("enabled", True):
            await safe_reply_text(query.message, "Yeh plan paused hai.")
            return
        price = int(slot.get("price") or 150)
        applied = context.user_data.get("applied_coupon")
        coupon_code = ""
        if isinstance(applied, dict) and applied.get("slot_idx") == idx:
            price = int(applied.get("price") or price)
            coupon_code = str(applied.get("code") or "")
        days = int(slot.get("duration_days") or 7)
        delete_delay = max(15, int(settings.get("media_auto_delete_seconds") or AUTO_DELETE_SECONDS))
        tracked_ids = await send_slot_custom_or_default_media(query.message, slot, em)
        caption = (
            f"{em['box']} <b>{html.escape(str(slot.get('button_name')))}</b>\n\n"
            f"Validity: <b>{days} Days</b> | Price: <b>₹{price}</b>\n"
            f"{html.escape(str(slot.get('text') or ''))}\n"
            f"<i>Includes {len(get_active_channels(state))} VIP channel(s). Preview deletes in {delete_delay}s.</i>"
        )
        msg = await safe_reply_text(query.message, caption, reply_markup=build_plan_checkout_buttons(idx, price, slot.get("style"), state, coupon_code))
        if msg and msg.message_id:
            tracked_ids.append(msg.message_id)
        schedule_auto_delete(context, chat_id, tracked_ids, delete_delay)
        return

    if data.startswith("pay_slot:"):
        idx = max(0, min(4, int(data.split(":", 1)[1])))
        slot = slots[idx]
        base_price = int(slot.get("price") or 150)
        price = base_price
        coupon_code = ""
        applied = context.user_data.get("applied_coupon")
        if isinstance(applied, dict) and applied.get("slot_idx") == idx:
            ok, final_p, _ = apply_coupon_discount(state, str(applied.get("code") or ""), base_price)
            if ok:
                price = final_p
                coupon_code = str(applied.get("code") or "").upper()
        order_id = f"ORD{int(time.time())}{caller.id % 1000}"
        state.setdefault("orders", {})[order_id] = {
            "order_id": order_id,
            "user_id": caller.id,
            "chat_id": chat_id,
            "full_name": caller.full_name,
            "username": caller.username or "Not set",
            "slot_idx": idx,
            "title": str(slot.get("button_name")),
            "duration_days": int(slot.get("duration_days") or 7),
            "price": price,
            "coupon_code": coupon_code,
            "status": "pending",
            "created_at": time.time(),
        }
        save_state(state)
        qr_media = get_qr_media(state, slot, price, order_id)
        cp_line = f"Coupon: <code>{coupon_code}</code>\n" if coupon_code else ""
        upi_line = f"UPI ID: <code>{html.escape(UPI_ID)}</code>\n" if UPI_ID else ""
        qr_text = (
            f"{em['qr']} <b>PAYMENT QR CODE</b>\n\n"
            f"Order ID: <code>{order_id}</code>\n"
            f"Plan: {html.escape(str(slot.get('button_name')))}\n"
            f"{cp_line}{upi_line}Price: <b>₹{price}</b>\n\n"
            "Scan karke payment karein aur <b>Check Payment</b> dabayein."
        )
        try:
            await query.message.reply_photo(photo=qr_media, caption=qr_text, parse_mode="HTML", reply_markup=build_qr_back_check_keyboard(order_id))
        except Exception:
            await safe_reply_text(query.message, qr_text, reply_markup=build_qr_back_check_keyboard(order_id))
        return

    if data.startswith("check_pay:"):
        order_id = data.split(":", 1)[1].strip()
        order = (state.get("orders") or {}).get(order_id)
        if not order or order.get("user_id") != caller.id:
            await safe_reply_text(query.message, "Order not found.")
            return
        target_admin = get_target_admin_chat_id(state)
        if target_admin != 0:
            await safe_send_message(
                context.bot,
                target_admin,
                f"{em['check']} <b>PAYMENT CHECK ALERT</b>\n"
                f"User: {html.escape(str(order.get('full_name')))} (<code>{order['user_id']}</code>)\n"
                f"Order: <code>{order_id}</code> | {html.escape(str(order['title']))}\n"
                f"Amount: <b>₹{order['price']}</b> {order.get('coupon_code') or ''}",
                reply_markup=InlineKeyboardMarkup([[make_styled_button("Approve & Send URLs", f"pay_approve:{order_id}", "success"), make_styled_button("Reject", f"pay_reject:{order_id}", "danger")]]),
            )
        await safe_reply_text(query.message, "✅ Payment check request sent to admin!", reply_markup=InlineKeyboardMarkup([[make_styled_button("Back", "go_back", "primary")]]))
        return

    if data.startswith(("pay_approve:", "pay_reject:")):
        if not is_authorized_admin(caller.id, state):
            return
        action, order_id = data.split(":", 1)
        order = (state.get("orders") or {}).get(order_id)
        if not order or order.get("status") != "pending":
            await query.answer("Order already processed.", show_alert=True)
            return
        if action == "pay_approve":
            order["status"] = "approved"
            save_state(state)
            slot = slots[max(0, min(4, int(order.get("slot_idx", 0))))]
            ok, urls, _ = await grant_subscription_and_send_link(
                context.bot,
                int(order["user_id"]),
                int(order["chat_id"]),
                str(order.get("full_name") or "User"),
                str(order.get("username") or "Not set"),
                slot,
                order_id,
                int(order.get("price") or 0),
                str(order.get("coupon_code") or ""),
                "Payment Approved",
            )
            note = f"Sent {len(urls)} one-time link(s) + auto-delete active." if ok else "Saved without link (check channel rights)."
            try:
                await query.edit_message_text(text=f"{query.message.text or ''}\n\n<b>APPROVED</b> — {html.escape(note)}", parse_mode="HTML", reply_markup=None)
            except Exception:
                pass
        else:
            order["status"] = "rejected"
            save_state(state)
            await safe_send_message(context.bot, int(order["chat_id"]), f"❌ Payment rejected for Order <code>{order_id}</code>.")
            try:
                await query.edit_message_text(text=f"{query.message.text or ''}\n\n<b>REJECTED</b>", parse_mode="HTML", reply_markup=None)
            except Exception:
                pass


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Unhandled exception:", exc_info=context.error)


async def post_init(application: Application) -> None:
    global _EXPIRY_TASK_STARTED
    await application.bot.set_my_commands(
        [
            BotCommand("start", "Plans menu & offers"),
            BotCommand("mysub", "My subscription & referral link"),
            BotCommand("admin", "All-in-One Admin Panel"),
            BotCommand("checkexpiry", "Admin: Sweep expired URLs & members"),
            BotCommand("addsub", "Admin: Activate member manually"),
        ]
    )
    if not _EXPIRY_TASK_STARTED:
        _EXPIRY_TASK_STARTED = True
        asyncio.create_task(_background_expiry_loop(application))
        logger.info("All-in-One expiry, multi-channel cleanup & reminder loop started.")


def main() -> None:
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN environment variable is missing!")
    start_24x7_server(PORT)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("mysub", mysub_command))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("checkexpiry", checkexpiry_command))
    app.add_handler(CommandHandler("addsub", addsub_command))
    app.add_handler(MessageHandler(filters.PHOTO, handle_admin_photo_input))
    app.add_handler(MessageHandler(filters.VIDEO, handle_admin_video_input))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(CallbackQueryHandler(on_button_click))
    app.add_error_handler(error_handler)
    logger.info("All-in-One Subscription Bot started...")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
