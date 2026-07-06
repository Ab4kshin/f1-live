import hashlib
import hmac
import json
import logging
from urllib.parse import parse_qsl

from .config import settings

logger = logging.getLogger("f1live")

# Tokens that clearly mean "not configured". If the backend validates with one
# of these while the bot uses the real token, every check fails as "bad
# signature" — so we surface a much clearer error instead.
_PLACEHOLDER_TOKENS = {"", "123456:PASTE_YOUR_TOKEN_HERE"}


class InitDataError(Exception):
    pass


def _hmac_hex(data_check_string: str) -> str:
    secret_key = hmac.new(
        b"WebAppData", settings.bot_token.encode(), hashlib.sha256
    ).digest()
    return hmac.new(
        secret_key, data_check_string.encode(), hashlib.sha256
    ).hexdigest()


def _build_dcs(fields: dict) -> str:
    return "\n".join(f"{k}={fields[k]}" for k in sorted(fields.keys()))


def validate_init_data(init_data: str) -> dict:
    """Проверяет подпись Telegram initData (HMAC-SHA256).
    Возвращает распарсенные поля. Кидает InitDataError при провале."""
    if not init_data:
        raise InitDataError("empty init data")
    if settings.bot_token in _PLACEHOLDER_TOKENS:
        raise InitDataError(
            "BOT_TOKEN is not set in backend/.env (still the placeholder). "
            "Run './f1live.sh config' so the backend and the bot use the SAME token."
        )

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        raise InitDataError("no hash")

    # Telegram added an Ed25519 `signature` field (for third-party validation).
    # Clients disagree on whether it belongs in the HMAC data-check-string, so
    # accept BOTH: signature excluded (current spec) or included (older clients).
    signature = parsed.pop("signature", None)

    candidates = [parsed]
    if signature is not None:
        with_sig = dict(parsed)
        with_sig["signature"] = signature
        candidates.append(with_sig)

    matched = any(
        hmac.compare_digest(_hmac_hex(_build_dcs(fields)), received_hash)
        for fields in candidates
    )
    if not matched:
        # Diagnostic that never leaks the token itself.
        logger.warning(
            "initData bad signature (token_len=%d, had_signature=%s, fields=%s)",
            len(settings.bot_token),
            signature is not None,
            sorted(parsed.keys()),
        )
        raise InitDataError("bad signature")

    user = {}
    if "user" in parsed:
        try:
            user = json.loads(parsed["user"])
        except (ValueError, TypeError):
            user = {}
    return {"user": user, "raw": parsed}


def get_user_id(init_data: str) -> int:
    data = validate_init_data(init_data)
    uid = data["user"].get("id")
    if not uid:
        raise InitDataError("no user id")
    return int(uid)
