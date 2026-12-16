import base64
import math
import re
import secrets
import struct
import threading
import time
import zlib
from collections import deque


_DIGITS = (
    (14, 17, 19, 21, 25, 17, 14), (4, 12, 4, 4, 4, 4, 14),
    (14, 17, 1, 2, 4, 8, 31), (30, 1, 1, 14, 1, 1, 30),
    (2, 6, 10, 18, 31, 2, 2), (31, 16, 16, 30, 1, 1, 30),
    (14, 16, 16, 30, 17, 17, 14), (31, 1, 2, 4, 8, 8, 8),
    (14, 17, 17, 14, 17, 17, 14), (14, 17, 17, 15, 1, 1, 14),
)
_LOCK = threading.Lock()
_CHALLENGES = {}
_RATES = {}


def _chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))


def _image(answer):
    width, height = 166, 48
    step = width + 1
    pixels = bytearray(bytes((0,)) + bytes((20,)) * width) * height
    rng = secrets.SystemRandom()
    for _ in range(580):
        x, y = rng.randrange(width), rng.randrange(height)
        pixels[y * step + x + 1] = rng.randrange(34, 86)
    for index, digit in enumerate(answer):
        rows = _DIGITS[int(digit)]
        left, top = 7 + index * 26 + rng.randint(-1, 2), rng.randint(8, 13)
        slope = rng.uniform(-0.15, 0.15)
        for y in range(28):
            shift = round((y - 14) * slope)
            for x in range(20):
                if rows[y // 4] & (16 >> (x // 4)):
                    pixels[(top + y) * step + left + x + shift + 1] = 224 - (x + y) // 3
    for baseline in (15, 32):
        phase = rng.uniform(0, math.tau)
        for x in range(width):
            y = baseline + round(5 * math.sin(x / 19 + phase))
            pixels[y * step + x + 1] = 113
    png = (b'\x89PNG\r\n\x1a\n' +
           _chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 0, 0, 0, 0)) +
           _chunk(b'IDAT', zlib.compress(pixels)) + _chunk(b'IEND', b''))
    return 'data:image/png;base64,' + base64.b64encode(png).decode('ascii')


def issue(browser):
    answer = f'{secrets.randbelow(1_000_000):06d}'
    challenge = secrets.token_hex(16)
    now = time.monotonic()
    with _LOCK:
        for key, record in list(_CHALLENGES.items()):
            if record[2] <= now:
                del _CHALLENGES[key]
        if len(_CHALLENGES) >= 4096:
            return None
        _CHALLENGES[challenge] = browser, answer, now + 180
    return challenge, _image(answer)


def check(browser, challenge, answer):
    with _LOCK:
        record = _CHALLENGES.get(challenge)
        if not record or record[0] != browser:
            return False
        del _CHALLENGES[challenge]
    return (record[2] > time.monotonic() and isinstance(answer, str)
            and re.fullmatch(r'[0-9]{6}', answer) is not None
            and secrets.compare_digest(record[1], answer))


def limit(action, source, maximum, window, *, record=True):
    """Return seconds to wait, or zero and optionally count the request."""
    now = time.monotonic()
    key = action, source
    with _LOCK:
        existing = _RATES.get(key)
        attempts = existing[0] if existing else deque()
        while attempts and attempts[0] <= now - window:
            attempts.popleft()
        if len(attempts) >= maximum:
            return max(1, math.ceil(attempts[0] + window - now))
        if record:
            if len(_RATES) >= 8192:
                for expired_key, (_, expiry) in list(_RATES.items()):
                    if expiry <= now:
                        del _RATES[expired_key]
                if key not in _RATES and len(_RATES) >= 8192:
                    return 60
            attempts.append(now)
            _RATES[key] = attempts, now + window
        return 0


def reset_limit(action, source):
    with _LOCK:
        _RATES.pop((action, source), None)
