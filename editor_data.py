"""Old devices.json field helpers for the Serial Port Device Editor.

Taken from 03_Serial_Port ``device_data.py`` on
``cursor/empty-port-list-ui-53bd``. Only the symbols the editor imports,
plus the helpers those symbols call. This is the commands / init-steps
format, not the ``sequence`` format in 03_Serial_Port PR #22.
"""

RESET_LINES = ("DTR", "RTS")
TTL_LEVELS = ("High", "Low")


def parse_usb_id(value):
    """USB vendor/product ID as int, or None. Accepts hex, decimal, and '0x10C4:0xEA60'."""
    if value is None or value == "":
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text or text.lower() == "unknown":
            return None
        if ":" in text:
            text = text.split(":", 1)[0].strip()
        try:
            return int(text, 0)
        except ValueError:
            if text.isdigit() or (text.startswith("-") and text[1:].isdigit()):
                return int(text, 10)
            return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def format_usb_id(value):
    """Canonical file form, e.g. '0x10C4'. None if the value is not an ID."""
    number = parse_usb_id(value)
    if number is None:
        return None
    return f"0x{number:04X}"


def _parse_hex_id_token(text):
    """USB ID as int from hex with or without 0x (editor field tokens)."""
    if text is None:
        return None
    token = str(text).strip()
    if not token or token.lower() == "unknown":
        return None
    try:
        return int(token, 16)
    except ValueError:
        return None


def parse_controllers_text(text):
    """Parse '0403:6001, 10C4' into controllers [{'vid': '0x0403', 'pid': '0x6001'}, ...].

    Comma-separated entries. PID is optional. Hex with or without 0x.
    Blank or whitespace is []. Invalid tokens are skipped.
    """
    if text is None:
        return []
    entries = []
    for part in str(text).split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            left, right = part.split(":", 1)
            vid = _parse_hex_id_token(left)
            pid = _parse_hex_id_token(right)
        else:
            vid = _parse_hex_id_token(part)
            pid = None
        if vid is None:
            continue
        entry = {"vid": format_usb_id(vid)}
        if pid is not None:
            formatted_pid = format_usb_id(pid)
            if formatted_pid is not None:
                entry["pid"] = formatted_pid
        entries.append(entry)
    return entries


def format_controllers_text(controllers):
    """controllers list -> '0x0403:0x6001, 0x10C4'. Blank if none."""
    parts = []
    for item in controllers or []:
        if not isinstance(item, dict):
            continue
        vid = format_usb_id(item.get("vid"))
        if vid is None:
            continue
        pid = format_usb_id(item.get("pid"))
        parts.append(f"{vid}:{pid}" if pid else vid)
    return ", ".join(parts)


def _migrate_controllers(device):
    """Keep an explicit controllers list, including []. Old files use vendor_ids."""
    controllers = device.get("controllers")
    if isinstance(controllers, list):
        migrated = []
        for item in controllers:
            if not isinstance(item, dict):
                continue
            vid = format_usb_id(item.get("vid"))
            if vid is None:
                continue
            entry = {"vid": vid}
            pid = format_usb_id(item.get("pid"))
            if pid is not None:
                entry["pid"] = pid
            migrated.append(entry)
        return migrated
    migrated = []
    vendor_ids = device.get("vendor_ids") or []
    product_ids = device.get("product_ids") or []
    pids = [format_usb_id(pid) for pid in product_ids]
    pids = [pid for pid in pids if pid]
    for vendor in vendor_ids:
        vid = format_usb_id(vendor)
        if vid is None:
            continue
        if pids:
            migrated.extend({"vid": vid, "pid": pid} for pid in pids)
        else:
            migrated.append({"vid": vid})
    return migrated


def controllers_field_text(device):
    """Editor Port VID:PID value from controllers (or old vendor_ids)."""
    return format_controllers_text(_migrate_controllers(device or {}))


def _as_int(value, default=None):
    if value is None or value == "":
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def format_init_steps_text(steps):
    """Editor text: one `wait N` / `send ...` line per step."""
    lines = []
    for step in steps or []:
        if not isinstance(step, dict):
            continue
        if "send" in step:
            payload = "" if step.get("send") is None else str(step.get("send"))
            escaped = (
                payload.replace("\\", "\\\\").replace("\r", "\\r").replace("\n", "\\n")
            )
            lines.append(f"send {escaped}")
        if "pause_ms" in step:
            lines.append(f"wait {max(0, _as_int(step.get('pause_ms'), 0) or 0)}")
    return "\n".join(lines)


def parse_init_steps_text(text):
    """Parse editor text into initialize.steps. Blank → []."""
    steps = []
    if text is None:
        return steps
    for raw in str(text).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        lower = line.lower()
        if lower.startswith("wait ") or lower.startswith("pause_ms "):
            number = line.split(None, 1)[1].strip()
            steps.append({"pause_ms": max(0, _as_int(number, 0) or 0)})
            continue
        if lower.startswith("send "):
            payload = line.split(None, 1)[1]
            try:
                payload = payload.encode("utf-8").decode("unicode_escape")
            except UnicodeDecodeError:
                pass
            steps.append({"send": payload})
            continue
        if lower.startswith("send"):
            steps.append({"send": ""})
    return steps

