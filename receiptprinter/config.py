"""Where settings live on the Pi.

    ~/.config/receiptprinter/receiptprinter.env   bot token + printer USB IDs (secret, chmod 600)
    ~/.config/receiptprinter/senders.toml         Telegram user ID = first name on the Slip
    ~/.config/receiptprinter/state.json           Held Messages etc. (written by the app)

Override the folder with RECEIPTPRINTER_HOME.
"""

import os
import tomllib
from pathlib import Path


class ConfigError(Exception):
    pass


def home() -> Path:
    default = Path.home() / ".config" / "receiptprinter"
    return Path(os.environ.get("RECEIPTPRINTER_HOME", default))


def bot_token() -> str:
    token = os.environ.get("RECEIPTPRINTER_BOT_TOKEN", "").strip()
    if not token:
        raise ConfigError(
            "RECEIPTPRINTER_BOT_TOKEN is not set. Put it in "
            f"{home() / 'receiptprinter.env'} (from @BotFather)."
        )
    return token


def printer_usb_ids() -> tuple[int, int]:
    """RECEIPTPRINTER_USB=0fe6:811e  (vendor:product, hex, as shown by `lsusb`)."""
    raw = os.environ.get("RECEIPTPRINTER_USB", "").strip()
    try:
        vendor, product = raw.split(":")
        return int(vendor, 16), int(product, 16)
    except ValueError:
        raise ConfigError(
            f"RECEIPTPRINTER_USB must look like 0fe6:811e (see `lsusb`), got {raw!r}"
        ) from None


def senders(path: Path | None = None) -> dict[int, str]:
    path = path or home() / "senders.toml"
    if not path.exists():
        raise ConfigError(f"{path} not found. Run `whoami`, then add: 583920471 = \"James\"")
    with path.open("rb") as f:
        table = tomllib.load(f)
    try:
        return {int(user_id): str(name) for user_id, name in table.items()}
    except ValueError:
        raise ConfigError(f"{path}: keys must be numeric Telegram user IDs") from None
