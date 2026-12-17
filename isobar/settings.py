"""User settings stored as JSON in the config dir."""

import copy
import ipaddress
import json
import math
import os
import re
import threading
from urllib.parse import urlparse

from .paths import config_dir

DEFAULTS = {
    "units": "us",              # us | metric
    "clock": "12",              # 12 | 24
    "theme": "system",          # system | dark | light | midnight | verdigris | kawaii-light | kawaii-dark
    "start_view": "now",        # now | forecast | radar | outlooks | alerts | discussion
    "basemap": "satellite",     # satellite | auto | dark | light | streets (all but satellite need a CARTO key)
    "carto_key": "",            # free key from carto.com/basemaps/apikey
    "radar_palette": "default",
    "radar_opacity": 0.85,
    "radar_min_dbz": 5,
    "radar_loop_minutes": 60,
    "radar_speed_ms": 450,
    "radar_product": "refl",    # refl | vel | srv | tops | rain | future | sat | wind | temp
    "radar_site": "mosaic",     # mosaic | auto | radar ID such as FFC
    "radar_options": {"rain": "q2-n1p", "sat": "13", "reports": "12"},
    "radar_panel_open": True,   # radar product list unfolded (wide windows only)
    "radar_layers": {
        "warnings": True,
        "watches": True,
        "advisories": False,
        "outlook": False,
        "counties": False,
        "sites": False,
        "mcd": True,
        "reports": False,
        "attrs": False,         # NEXRAD storm cells: TVS, mesocyclone, hail
        "tropical": True,       # NHC cones; nothing shows outside hurricane season
        "labels": False,        # TO, SV, FF... written on warning shapes
    },
    "discussion_product": "afd",  # afd | hwo
    "notify": "warnings",       # off | warnings | watches | all
    "quiet_start": -1,          # hour quiet hours begin, -1 for none; critical alerts still come through
    "quiet_end": 7,             # hour quiet hours end
    "critical_sound": True,     # tornado warnings and emergencies make a sound and stay up
    "tray_on_close": False,
    "autostart": False,         # start at login, hidden in the tray (desktop)
    "follow_location": False,   # Android: move "location" to where the phone is when the app opens
    "afd_changes": True,        # mark what changed since the previous discussion
    # Android home screen widgets.
    "widget_place": None,       # None follows "location"; or a {"name", "lat", "lon"} of its own
    "widget_theme": "app",      # app (same as the app) | system | dark | light | midnight | verdigris | kawaii-light | kawaii-dark
    "widget_bg": "solid",       # solid | translucent | clear
    "widget_alerts": True,      # show warnings and watches for the widget's place
    "widget_details": True,     # feels like, high and low, rain chance
    "widget_hours": True,       # the next few hours, on the wide widget
    "location": None,           # {"name", "lat", "lon"}
    "saved": [],                # list of {"name", "lat", "lon", "notify"}
    # Isobar Servers, in priority order: {"label", "address", "key", "enabled"}.
    # Empty means Isobar talks to the providers directly, as it always has.
    "servers": [],
    "servers_direct": True,     # go direct to the providers when every server fails
}

# Reentrant, since save() holds it across its own load() so two saves at
# once can't both read the old file and drop each other's change.
_lock = threading.RLock()


def _file():
    return config_dir() / "settings.json"


# Values that end up inside URLs or file names get a strict shape. Anything
# that doesn't fit is dropped and the previous value stays.
PATTERNS = {
    "radar_site": re.compile(r"mosaic|auto|[A-Z0-9]{3,4}"),
    "carto_key": re.compile(r"[A-Za-z0-9._~-]{0,200}"),
    "radar_product": re.compile(r"[a-z]{2,12}"),
    "radar_palette": re.compile(r"[a-z0-9_-]{1,24}"),
    "start_view": re.compile(r"[a-z]{2,16}"),
}
OPTION_VALUE = re.compile(r"[a-z0-9-]{1,16}")

# Settings with a fixed set of answers. Anything else is dropped, since a
# stray value like theme "foo" would leave the page unstyled.
ENUMS = {
    "units": {"us", "metric"},
    "clock": {"12", "24"},
    "theme": {"system", "dark", "light", "midnight", "verdigris", "kawaii-light", "kawaii-dark"},
    "widget_theme": {"app", "system", "dark", "light", "midnight", "verdigris", "kawaii-light", "kawaii-dark"},
    "widget_bg": {"solid", "translucent", "clear"},
    # "hourly" is the old name of the forecast view, kept so old files still load.
    "start_view": {"now", "forecast", "hourly", "radar", "outlooks", "alerts", "discussion"},
    "basemap": {"satellite", "auto", "dark", "light", "streets"},
    "notify": {"off", "warnings", "watches", "all"},
    "radar_product": {"refl", "vel", "srv", "tops", "rain", "future", "sat", "wind", "temp"},
    "discussion_product": {"afd", "hwo"},
}

# Numbers are clamped into these ranges rather than rejected. A loop speed of
# 0 ms would otherwise spin the radar timer as fast as the browser allows.
RANGES = {
    "radar_opacity": (0.1, 1.0),
    "radar_min_dbz": (-32, 75),
    "radar_loop_minutes": (10, 180),
    "radar_speed_ms": (100, 3000),
    "quiet_start": (-1, 23),
    "quiet_end": (0, 23),
}
# Settings that hold whole numbers.
INTEGERS = {"quiet_start", "quiet_end"}
MAX_SAVED = 50
MAX_SERVERS = 10
SERVER_KEY = re.compile(r"[!-~]{1,200}")       # printable, no spaces
SERVER_LABEL = re.compile(r"[^\x00-\x1f\x7f]{1,40}")


# Host names that only mean something on your own network.
LOCAL_SUFFIXES = (".local", ".lan", ".home.arpa", ".internal", ".localdomain", ".ts.net")
# Tailscale and other carrier-grade NAT addresses, which Python doesn't call private.
CGNAT = ipaddress.ip_network("100.64.0.0/10")


def local_host(host):
    """True for an address that stays on your own network: loopback, private,
    link-local or CGNAT (Tailscale) addresses, a name with no dots, or a name
    under one of LOCAL_SUFFIXES. A key sent over plain http is readable by
    every network it crosses, so http is only allowed to these."""
    host = (host or "").strip("[]").lower().rstrip(".")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return "." not in host or host.endswith(LOCAL_SUFFIXES)
    return ip.is_private or ip.is_loopback or ip.is_link_local or (ip.version == 4 and ip in CGNAT)


def _server(value):
    """A cleaned server entry, or None if it can't be used. The address keeps
    only scheme, host and port. http is allowed only for a server on your own
    network (see local_host), since the key would otherwise cross the internet
    in the clear."""
    if not isinstance(value, dict):
        return None
    address = str(value.get("address") or "").strip()
    parsed = urlparse(address)
    if (parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path not in ("", "/") or len(address) > 200
            or any(c in address for c in " \t\r\n")):
        return None
    try:
        port = parsed.port
    except ValueError:
        return None
    if parsed.scheme == "http" and not local_host(parsed.hostname):
        return None
    host = parsed.hostname
    if ":" in host:
        host = f"[{host}]"
    address = f"{parsed.scheme}://{host}{f':{port}' if port else ''}"
    key = str(value.get("key") or "").strip()
    if key and not SERVER_KEY.fullmatch(key):
        return None
    label = str(value.get("label") or "").strip()
    if not SERVER_LABEL.fullmatch(label):
        label = parsed.hostname[:40]
    return {"label": label, "address": address, "key": key, "enabled": value.get("enabled") is not False}


def _place(value, keep_notify=False):
    """A {name, lat, lon} dict with sane values, or None. Saved places also
    keep "notify", whether alerts for them become notifications."""
    if not isinstance(value, dict):
        return None
    try:
        lat, lon = float(value.get("lat")), float(value.get("lon"))
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    name = str(value.get("name") or f"{lat:.3f}, {lon:.3f}")[:120]
    place = {"name": name, "lat": lat, "lon": lon}
    if keep_notify:
        place["notify"] = value.get("notify") is True
    return place


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _valid(key, default, value):
    """Return the cleaned value, or raise ValueError if it doesn't fit."""
    if key in ("location", "widget_place"):
        if value is None:
            return None
        place = _place(value)
        if place is None:
            raise ValueError(key)
        return place
    if key == "saved":
        if not isinstance(value, list):
            raise ValueError(key)
        places = [p for p in (_place(v, keep_notify=True) for v in value[:MAX_SAVED]) if p]
        return places
    if key == "servers":
        if not isinstance(value, list):
            raise ValueError(key)
        return [s for s in (_server(v) for v in value[:MAX_SERVERS]) if s]
    if key == "radar_options":
        if not isinstance(value, dict):
            raise ValueError(key)
        return {k: v for k, v in value.items() if k in default and isinstance(v, str) and OPTION_VALUE.fullmatch(v)}
    if isinstance(default, bool):
        if not isinstance(value, bool):
            raise ValueError(key)
        return value
    if isinstance(default, (int, float)):
        if not _number(value):
            raise ValueError(key)
        if key in RANGES:
            lo, hi = RANGES[key]
            value = min(hi, max(lo, value))
        if key in INTEGERS:
            value = int(round(value))
        return value
    if isinstance(default, str):
        if not isinstance(value, str) or len(value) > 200:
            raise ValueError(key)
        if key in ENUMS and value not in ENUMS[key]:
            raise ValueError(key)
        pattern = PATTERNS.get(key)
        if pattern is not None and not pattern.fullmatch(value):
            raise ValueError(key)
        return value
    raise ValueError(key)


def _merge(base, extra):
    out = dict(base)
    for key, value in (extra or {}).items():
        if key not in base:
            continue
        if key == "radar_layers" and isinstance(base[key], dict) and isinstance(value, dict):
            out[key] = _merge(base[key], value)
            continue
        try:
            cleaned = _valid(key, DEFAULTS.get(key, base[key]), value)
        except ValueError:
            continue
        if key == "radar_options":
            cleaned = {**base[key], **cleaned}
        out[key] = cleaned
    return out


# The last parsed file, keyed by its modification time and size. load() runs
# several times per refresh (every server lookup asks for the server list), so
# re-reading and re-cleaning the file each time was wasted work. Callers get a
# copy, since some of them add to the dict they're handed.
_cached = None          # (signature, merged settings)


def _signature():
    try:
        st = _file().stat()
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size, st.st_ino)


def load() -> dict:
    global _cached
    with _lock:
        sig = _signature()
        if sig is not None and _cached is not None and _cached[0] == sig:
            return copy.deepcopy(_cached[1])
        try:
            data = json.loads(_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        merged = _merge(DEFAULTS, data)
        _cached = (sig, merged) if sig is not None else None
        return copy.deepcopy(merged)


def save(patch: dict) -> dict:
    global _cached
    with _lock:
        merged = _merge(load(), patch)
        tmp = _file().with_suffix(".tmp")
        # Owner-only: the file can hold a CARTO key, server keys and your saved places.
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(merged, indent=2))
        tmp.replace(_file())
        # Two writes inside one clock tick can leave the same mtime, so the
        # cache is dropped rather than trusted to notice.
        _cached = None
    return copy.deepcopy(merged)
