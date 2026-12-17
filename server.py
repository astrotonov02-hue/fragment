import copy
import html
import http.server
import gzip
import json
import os
import math
import pathlib
import random
import re
import tempfile
import base64
import hashlib
import ipaddress
import threading
import time
import unicodedata
import signup_captcha

def full_wallet_addr(seed):
    digest = hashlib.sha256(str(seed).encode('utf-8')).digest()
    body = base64.urlsafe_b64encode(digest + digest[:4]).decode('ascii').rstrip('=')[:46]
    return 'UQ' + body
TYPING_STATUS = {}
CREATOR_USERNAMES = {'@clouder', '@owner'}
import hmac
import secrets
ADMIN_OWNER_USERNAME = '@owner'
ADMIN_ACCESS_CODE = 'hhj9AGDS9HJ=IFJ'
ADMIN_TOKENS = {}
LAST_SEEN = {}


def presence_info(uid):
    ts_val = LAST_SEEN.get(uid, 0)
    if ts_val and (time.time() - ts_val) < 25:
        return True, 'в сети'
    if not ts_val:
        return False, 'был(а) недавно'
    diff = int(time.time() - ts_val)
    if diff < 60:
        return False, 'был(а) только что'
    if diff < 3600:
        return False, f'был(а) {diff // 60} мин. назад'
    if diff < 86400:
        return False, f'был(а) {diff // 3600} ч. назад'
    return False, f'был(а) {diff // 86400} дн. назад'
COW_ROUTES = {
    'calm': (12, 14, 17, 20, 23, 26),
    'normal': (16, 20, 24, 28, 32, 36),
    'rush': (23, 27, 31, 35, 40, 45),
}
CRASH_SPEED = 0.21
COMMUNITY_CHAT_ID = 'community_chat'


def ensure_community_chat():
    chat = db.get_shared_chat(COMMUNITY_CHAT_ID)
    if not chat:
        chat = {
            'id': COMMUNITY_CHAT_ID,
            'type': 'group',
            'title': 'Fragment Community',
            'username': '@chat',
            'verified': True,
            'admins': ['@clouder', '@owner'],
            'muted': [],
            'members': [],
            'member_ids': [],
            'avatar': 'FC',
            'status': 'Официальный чат',
            'messages': [{
                'id': 'community_welcome',
                'from': '@owner',
                'from_name': 'Fragment Official',
                'text': 'Добро пожаловать в общий чат Fragment! Админы: @clouder и @owner.',
                'time': '12:00',
            }],
        }
        db.save_shared_chat(chat)
    elif not chat.get('verified') or chat.get('username') != '@chat':
        chat['verified'] = True
        chat['username'] = '@chat'
        chat['admins'] = ['@clouder', '@owner']
        db.save_shared_chat(chat)
    return chat


def mines_multiplier(total, mines, picked):
    if picked <= 0 or mines <= 0 or mines >= total or picked > (total - mines):
        return 1.0
    mult = 0.96 * math.comb(total, picked) / math.comb(total - mines, picked)
    return round(max(1.01, mult), 2)


def is_admin_owner(auth_user):
    return bool(auth_user and str(auth_user.get('username') or '').lower() in ('@clouder', '@owner'))
import urllib.parse
import urllib.request
import uuid
import db
from datetime import datetime, timezone, timedelta
MSK_TZ = timezone(timedelta(hours=3))
def msk_now(): return datetime.now(MSK_TZ)
from decimal import Decimal, ROUND_DOWN
from functools import lru_cache

ROOT = pathlib.Path(__file__).resolve().parent
DATA_DIR = ROOT / 'data'
STATE_FILE = DATA_DIR / 'state.json'
PORT = int(os.environ.get('PORT', '8099'))
STATE_LOCK = threading.RLock()
REQUEST_CTX = threading.local()
MAX_MUSIC_UPLOAD = 15 * 1024 * 1024
MAX_MUSIC_COVER = 3 * 1024 * 1024


def uploaded_audio_type(data):
    head = data[:4096]
    if b'ID3' in head[:128]:
        return 'audio/mpeg'
    for i in range(max(0, len(head) - 3)):
        b0, b1, b2 = head[i], head[i + 1], head[i + 2]
        if b0 == 0xFF and (b1 & 0xE0) == 0xE0 and (b1 & 0x06) != 0 and (b2 & 0xF0) != 0xF0 and (b2 & 0x0C) != 0x0C:
            return 'audio/mpeg'
        if b0 == 0xFF and b1 in (0xF0, 0xF1, 0xF8, 0xF9):
            return 'audio/aac'
    if data.startswith(b'RIFF') and data[8:12] == b'WAVE':
        return 'audio/wav'
    if data.startswith(b'OggS'):
        return 'audio/ogg'
    if data.startswith(b'fLaC'):
        return 'audio/flac'
    if len(data) >= 12 and data[4:8] == b'ftyp' and data[8:12] in (b'M4A ', b'M4B ', b'mp42', b'isom', b'iso2', b'aac '):
        return 'audio/mp4'
    if data.startswith(b'\x1a\x45\xdf\xa3'):
        return 'audio/webm'
    return None


def uploaded_cover_type(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n') and data[12:16] == b'IHDR':
        return 'image/png'
    if data.startswith(b'\xff\xd8\xff') and data.endswith(b'\xff\xd9'):
        return 'image/jpeg'
    if data.startswith(b'RIFF') and data[8:16] in (b'WEBPVP8 ', b'WEBPVP8L', b'WEBPVP8X'):
        return 'image/webp'
    return None

BASE_CRYPTO_COINS = {
    'TON': ('ton_balance', 0.76, 4, 0.016),
    'USDT': ('usdt_balance', 1.0, 4, 0.0005),
    'USDC': ('usdc_balance', 1.0, 4, 0.0005),
    'BTC': ('btc_balance', 95000.0, 8, 0.008),
    'ETH': ('eth_balance', 3200.0, 6, 0.010),
    'SOL': ('sol_balance', 185.0, 5, 0.015),
    'BNB': ('bnb_balance', 640.0, 5, 0.010),
    'XRP': ('xrp_balance', 2.25, 3, 0.016),
    'ADA': ('ada_balance', 0.92, 3, 0.016),
    'DOGE': ('doge_balance', 0.34, 2, 0.024),
    'AVAX': ('avax_balance', 40.0, 4, 0.016),
    'DOT': ('dot_balance', 7.8, 3, 0.015),
    'LINK': ('link_balance', 21.0, 4, 0.015),
    'MATIC': ('matic_balance', 0.54, 3, 0.016),
    'LTC': ('ltc_balance', 108.0, 4, 0.012),
    'UNI': ('uni_balance', 13.5, 4, 0.016),
    'TRX': ('trx_balance', 0.24, 2, 0.012),
    'SUI': ('sui_balance', 4.1, 3, 0.020),
    'APT': ('apt_balance', 11.2, 3, 0.018),
    'ARB': ('arb_balance', 0.95, 3, 0.018),
    'OP': ('op_balance', 2.1, 3, 0.018),
    'NEAR': ('near_balance', 6.4, 3, 0.018),
    'ATOM': ('atom_balance', 7.9, 3, 0.015),
    'SHIB': ('shib_balance', 2.6e-05, 0, 0.028),
    'PEPE': ('pepe_balance', 2e-05, 0, 0.030),
    'NOT': ('not_balance', 0.008, 0, 0.026),
    'DOGS': ('dogs_balance', 0.0005, 0, 0.028),
    'MAJOR': ('major_balance', 0.55, 2, 0.022),
    'HMSTR': ('hmstr_balance', 0.0025, 0, 0.026),
    'CATI': ('cati_balance', 0.35, 2, 0.022),
    'STON': ('ston_balance', 3.6, 3, 0.018),
    'GRAM': ('gram_balance', 0.005, 0, 0.024),
}
RATES_LOCK = threading.RLock()
LIVE_RATES = {sym: meta[1] for sym, meta in BASE_CRYPTO_COINS.items()}
LIVE_CHANGES = {sym: 0.0 for sym in BASE_CRYPTO_COINS}


def tick_live_rates():
    import random, time
    while True:
        time.sleep(600.0)
        with RATES_LOCK:
            for sym, (_, base, _, vol) in BASE_CRYPTO_COINS.items():
                cur = LIVE_RATES[sym]
                if sym in ('USDT', 'USDC'):
                    nxt = cur * (1.0 + random.uniform(-vol, vol)) + 0.25 * (1.0 - cur)
                    nxt = max(0.9985, min(1.0015, nxt))
                else:
                    pull = -0.025 * ((cur - base) / base)
                    nxt = cur * (1.0 + random.uniform(-vol, vol) + pull)
                    nxt = max(base * 0.55, min(base * 1.85, nxt))
                LIVE_RATES[sym] = nxt
                LIVE_CHANGES[sym] = round(((nxt - base) / base) * 100.0, 2)


def get_rates_snapshot():
    with RATES_LOCK:
        return dict(LIVE_RATES), dict(LIVE_CHANGES)

UPGRADE_PREVIEWS = {}
UPGRADE_ROLL_SCALE = 1_000_000
BUYER_WELCOME = 'Выкупаю NFT-подарки, номера +888 и юзернеймы. Нажми ниже, чтобы оценить инвентарь.'

DEFAULT_STATE = {
    'user': {
        'name': 'dj',
        'username': '@dj',
        'wallet': full_wallet_addr('dj_default'),
        'ton_balance': 1.0,
        'usdt_balance': 0.0,
        'not_balance': 0,
        'dogs_balance': 0,
        'btc_balance': 0.0,
        'eth_balance': 0.0,
        'sol_balance': 0.0,
        'major_balance': 0,
        'hmstr_balance': 0,
        'bnb_balance': 0.0,
        'xrp_balance': 0.0,
        'ada_balance': 0.0,
        'avax_balance': 0.0,
        'link_balance': 0.0,
        'trx_balance': 0.0,
        'pepe_balance': 0,
        'shib_balance': 0,
        'gram_balance': 0,
        'cati_balance': 0,
        'ston_balance': 0.0,
        'staked_ton': 0.0,
        'battery_charges': 20,
        'stars_balance': 0,
        'achievements_claimed': [],
        'sniper_bot': False,
        'farm': {
            'energy': 40,
            'max_energy': 40,
            'tap_lvl': 1,
            'energy_lvl': 1,
            'regen_lvl': 1,
            'rig_lvl': 0,
            'total_mined': 0.0,
            'last_ts': 0,
        },
        'status_text': 'online',
        'avatar_emoji': '',
        'bio': 'TON & Fragment Collector',
        'profile_bg': 'radial-gradient(circle at 50% 25%, rgba(10, 132, 255, 0.22), transparent 70%)',
        'premium_months': 0,
        'active_track': 0,
        'tracks': [],
    },
    'settings': {
        'theme': 'fragment',
        'accent': '#0a84ff',
        'show_floating_gifts': True,
        'show_premium_badge': False,
    },
    'owned_usernames': [],
    'owned_numbers': [],
    'owned_gifts': [],
    'regular_gifts': [],
    'issued_identifiers': {'number': [], 'username': []},
    'listings': [],
    'accounts': [
        {'username': '@dj', 'name': 'dj', 'avatar': 'D', 'status': 'online'},
    ],
    'chats': [
        {
            'id': 'buyer_bot',
            'type': 'bot',
            'title': 'Lowball Buyer Bot',
            'username': '@LowballBuyerBot',
            'avatar': '💸',
            'status': 'bot',
            'messages': [
                {
                    'id': 'buyer_welcome',
                    'from': '@LowballBuyerBot',
                    'from_name': 'Lowball Buyer Bot',
                    'text': BUYER_WELCOME,
                    'time': '21:00',
                    'buttons': [
                        [{'text': 'Оценить мои активы', 'action': 'buyer_scan'}]
                    ]
                }
            ],
        },
        {
            'id': 'dealer_bot',
            'type': 'bot',
            'title': 'Fragment Dealer Bot',
            'username': '@FragmentDealerBot',
            'avatar': '🤖',
            'status': 'bot',
            'messages': [
                {
                    'id': 'bot_welcome',
                    'from': '@FragmentDealerBot',
                    'from_name': 'Fragment Dealer Bot',
                    'text': 'Привет! Я продаю редкие NFT-подарки, +888 номера и @юзернеймы (иногда с оверпрайсом). Также можешь купить личного Sniper-бота, который ловит дорогие лоты по лоу-прайсу.',
                    'time': '20:58',
                    'buttons': [
                        [{'text': 'Купить NFT', 'action': 'offer_gift'}, {'text': 'Купить +888', 'action': 'offer_number'}],
                        [{'text': 'Купить @юзер', 'action': 'offer_username'}],
                        [{'text': 'Купить Sniper-бота (250 TON)', 'action': 'buy_sniper'}]
                    ]
                }
            ],
        },
    ],
    'history': [],
}

ROUTE_MAP = {
    '/': 'index.html',
    '/numbers': 'numbers.html',
    '/gifts': 'gifts.html',
    '/gift-shop': 'gift-shop.html',
    '/gifts.html': 'gifts.html',
    '/stars': 'stars.html',
    '/stars/buy': 'stars.html',
    '/stars/giveaway': 'stars.html',
    '/premium': 'premium.html',
    '/premium/gift': 'premium.html',
    '/premium/giveaway': 'premium.html',
    '/ads': 'ads.html',
    '/about': 'about.html',
    '/terms': 'terms.html',
    '/privacy': 'privacy.html',
    '/my/assets': 'my-assets.html',
    '/profile': 'my-assets.html',
    '/settings': 'settings.html',
    '/crash': 'crash.html',
    '/mines': 'mines.html',
    '/cow': 'cow.html',
    '/messages': 'messages.html',
    '/chat': 'messages.html',
    '/cases': 'cases.html',
    '/wallet': 'wallet.html',
    '/tonkeeper': 'wallet.html',
    '/farm': 'farm.html',
    '/miner': 'farm.html',
    '/market': 'market.html',
    '/p2p': 'market.html',
    '/upgrade': 'upgrade.html',
}

GIFT_MODELS = ['Nebula', 'Solaris', 'Onyx', 'Crystal', 'Prismatic', 'Cyber', 'Emerald', 'Velvet', 'Phantom', '1/1 Genesis']
BACKDROP_STYLES = {
    'Black Hole': 'radial-gradient(circle at 50% 45%, #2b1b4d 0%, #09060f 75%)',
    'Holographic': 'linear-gradient(135deg, #2a1f5d 0%, #114b5f 50%, #3d1c4a 100%)',
    'Liquid Gold': 'radial-gradient(circle at 50% 40%, #7a5410 0%, #241705 78%)',
    'Blood Moon': 'radial-gradient(circle at 50% 40%, #7a1428 0%, #19060b 78%)',
    'Cyber Neon': 'linear-gradient(135deg, #0b3954 0%, #087e8b 50%, #1f133b 100%)',
    'Prism Aura': 'linear-gradient(135deg, #1b2845 0%, #4b1d52 50%, #134e4a 100%)',
    'Void Onyx': 'radial-gradient(circle at 50% 45%, #262c36 0%, #0b0d11 78%)',
    'Frozen Aurora': 'linear-gradient(135deg, #0b2545 0%, #134074 50%, #0f4c5c 100%)',
}
GIFT_BACKDROPS = list(BACKDROP_STYLES.keys())
LOT_FILES = {'username': 'index.html', 'number': 'numbers.html', 'gift': 'gifts.html'}
LOT_BUCKETS = {'username': 'owned_usernames', 'number': 'owned_numbers', 'gift': 'owned_gifts'}
CASE_REWARDS = {
    'Rare': (45, 0.45),
    'Epic': (34, 0.80),
    'Legendary': (16, 1.32),
    'Mythic': (4, 1.85),
    '1/1 Exclusive': (1, 2.65),
}
BUYER_RATE = 0.80
NUMBER_MIN_VALUE = 500
NUMBER_CASE_MIN = 1200
def merge_defaults(state):
    migrate_identifiers = not isinstance(state.get('issued_identifiers'), dict)
    for k, v in DEFAULT_STATE.items():
        if not isinstance(state.get(k), type(v)):
            state[k] = copy.deepcopy(v)
        elif isinstance(v, dict):
            for sk, sv in v.items():
                if sk not in state[k]:
                    state[k][sk] = copy.deepcopy(sv)
    u_obj = state.get('user', {})
    w_val = str(u_obj.get('wallet') or '')
    if not w_val or '...' in w_val or len(w_val) < 32:
        u_obj['wallet'] = full_wallet_addr(u_obj.get('username') or u_obj.get('name') or 'fragment')
    is_cr = str(u_obj.get('username') or '').lower() in CREATOR_USERNAMES
    u_obj['is_creator'] = is_cr
    leg_titles = [t.get('title') for t in (u_obj.get('tracks') or [])]
    if leg_titles == ['Midnight TON', 'Fragment Echo', 'Astral Shard']:
        u_obj['tracks'] = []
        u_obj['active_track'] = 0
    for index, track in enumerate(u_obj.get('tracks') or []):
        if not track.get('id'):
            identity = json.dumps([index, track.get('title'), track.get('url')])
            track['id'] = track.get('upload_id') or uuid.uuid5(uuid.NAMESPACE_URL, identity).hex
    if is_cr:
        u_obj['premium_lifetime'] = True
        if int(u_obj.get('premium_months') or 0) < 9999:
            u_obj['premium_months'] = 9999
    if str(u_obj.get('username') or '').lower() == '@clouder' and not u_obj.get('pepe777_granted'):
        u_obj['pepe777_granted'] = True
        gifts_lst = state.setdefault('owned_gifts', [])
        if not any((g.get('title') or '').lower() == 'plush pepe #777' for g in gifts_lst):
            gifts_lst.insert(0, {
                'slug': 'plushpepe',
                'title': 'Plush Pepe #777',
                'model': 'Emerald',
                'model_key': 'aurora',
                'backdrop': 'Emerald Green',
                'backdrop_bg': 'radial-gradient(circle at 50% 45%, #126b48 0%, #091d15 78%)',
                'price': GIFT_FLOORS.get('plushpepe', 8500),
                'thumb': '/file/gifts/plushpepe/thumb.webp',
                'acquired_at': msk_now().strftime('%Y-%m-%d %H:%M'),
                'source': 'Creator Grant',
            })
    if str(u_obj.get('username') or '').lower() == '@clouder' and not u_obj.get('pepe_pack_2_granted'):
        u_obj['pepe_pack_2_granted'] = True
        gifts_lst = state.setdefault('owned_gifts', [])
        for num in (1337, 666, 333):
            title = f'Plush Pepe #{num}'
            if not any((g.get('title') or '').lower() == title.lower() for g in gifts_lst):
                gifts_lst.insert(0, {
                    'slug': 'plushpepe',
                    'title': title,
                    'model': 'Emerald',
                    'model_key': 'aurora',
                    'backdrop': 'Emerald Green',
                    'backdrop_bg': 'radial-gradient(circle at 50% 45%, #126b48 0%, #091d15 78%)',
                    'price': GIFT_FLOORS.get('plushpepe', 8500),
                    'thumb': '/file/gifts/plushpepe/thumb.webp',
                    'acquired_at': msk_now().strftime('%Y-%m-%d %H:%M'),
                    'source': 'Creator Grant',
                })
    for chat in state['chats']:
        for index, message in enumerate(chat['messages']):
            message.setdefault('id', f'legacy_{chat["id"]}_{index}')
            if chat['id'] == 'buyer_bot' and message['id'] == 'buyer_welcome':
                message['text'] = BUYER_WELCOME
            if message.get('from') == 'me':
                message['from'] = state['user']['username']
            elif message.get('from') == 'them':
                message['from'] = chat.get('username', '')
            message.setdefault('from_name', chat['title'] if message['from'] != state['user']['username']
                               else state['user']['name'])
    taken_u_clean = {str(x.get('name') or '').lower() for x in state.get('owned_usernames', [])}
    for u_ent in state.get('owned_usernames', []):
        nm = str(u_ent.get('name') or '')
        if re.fullmatch(r'@(?:tag|up)[0-9a-f]{6,10}', nm.lower()):
            fresh_u = pick_rare_nft_username(taken_u_clean)
            taken_u_clean.add(fresh_u.lower())
            u_ent['name'] = fresh_u
            u_ent['address'] = fresh_u.lstrip('@') + '.t.me'
    for lst_ent in state.get('listings', []):
        if lst_ent.get('kind') == 'username':
            lt = str(lst_ent.get('title') or '')
            if re.fullmatch(r'@(?:tag|up)[0-9a-f]{6,10}', lt.lower()):
                fresh_u = pick_rare_nft_username(taken_u_clean)
                taken_u_clean.add(fresh_u.lower())
                lst_ent['title'] = fresh_u
    state['regular_gifts'] = regular_gift_inventory(state)
    update_gift_valuations(state)
    update_issued_identifiers(state, include_history=migrate_identifiers)
    return state


def load_state():
    uid = getattr(REQUEST_CTX, 'user_id', None)
    if uid:
        st = db.load_user_state(uid, merge_defaults, DEFAULT_STATE)
        st['authenticated'] = True
        return st
    return db.load_state(merge_defaults, DEFAULT_STATE)


def sync_issued_identifiers_db(state, user_id=None):
    entries = []
    for kind in ('number', 'username', 'gift'):
        for key in state.get('issued_identifiers', {}).get(kind, ()):
            if key:
                entries.append((kind, key, user_id))
    for kind, field in (('number', 'number'), ('username', 'name'), ('gift', 'title')):
        for item in state.get(LOT_BUCKETS[kind], ()):
            val = item.get(field)
            if val:
                entries.append((kind, item_key(kind, val), user_id))
    for lot in state.get('listings', ()):
        kind = lot.get('kind')
        if kind in ('number', 'username', 'gift') and lot.get('title'):
            entries.append((kind, item_key(kind, lot['title']), user_id))
    if entries:
        db.record_issued_identifiers(entries)


def save_state(state, game=None):
    update_gift_valuations(state)
    update_issued_identifiers(state)
    uid = getattr(REQUEST_CTX, 'user_id', None)
    sync_issued_identifiers_db(state, uid)
    if uid:
        db.save_user_state(uid, state, game=game)
    else:
        db.save_state(state)


def save_accounts(states, chat=None):
    for uid, state in states.items():
        update_gift_valuations(state)
        update_issued_identifiers(state)
        sync_issued_identifiers_db(state, uid)
    db.save_user_states(states, chat)


def registered_user(username):
    handle = '@' + (username or '').strip().lstrip('@').lower()
    return next((user for user in db.registered_users().values() if user['username'].lower() == handle), None)


def direct_chat(state, recipient, recipient_state=None):
    uid = REQUEST_CTX.user_id
    member_ids = sorted([uid, recipient['id']])
    chat_id = 'dm_u_' + '_'.join(map(str, member_ids))
    existing = db.get_shared_chat(chat_id)
    if existing:
        return existing
    member_names = {state['user']['username'].lower(): uid, recipient['username'].lower(): recipient['id']}
    if recipient_state is None:
        recipient_state = db.load_user_state(recipient['id'], merge_defaults, DEFAULT_STATE)
    messages = {}
    for account in (state, recipient_state):
        for chat in account['chats']:
            if chat.get('type') != 'dm' or {m.lower() for m in chat.get('members', [])} != set(member_names):
                continue
            for message in chat.get('messages', []):
                if message['id'] not in messages:
                    messages[message['id']] = {**message, 'from_user_id': member_names.get(message.get('from', '').lower())}
    return {'id': chat_id, 'type': 'dm', 'member_ids': member_ids, 'messages': list(messages.values())}


def chat_view(chat, uid, users):
    peers = [users[member]['username'] for member in chat['member_ids'] if member in users]
    messages = [
        {**message, 'from': users[message['from_user_id']]['username']}
        if message.get('from_user_id') in users else message
        for message in chat.get('messages', [])
    ]
    if chat.get('type') == 'dm':
        peer = next((users[member] for member in chat['member_ids'] if member != uid and member in users), None)
        if peer is None:
            peer = users.get(uid, {'username': '@unknown', 'name': 'Unknown'})
        peer_u = {}
        if peer.get('id'):
            try:
                peer_u = db.load_user_state(peer['id'], merge_defaults, DEFAULT_STATE).get('user', {})
            except Exception:
                peer_u = {}
        disp_name = peer_u.get('name') or peer.get('name') or peer['username']
        is_on, st_txt = presence_info(peer.get('id'))
        return {**chat, 'members': peers, 'messages': messages, 'title': disp_name,
                'username': peer['username'],
                'avatar': disp_name[:2].upper(),
                'avatar_image': peer_u.get('avatar_image', ''),
                'avatar_emoji': peer_u.get('avatar_emoji', ''),
                'verified': peer['username'].lower() in CREATOR_USERNAMES,
                'online': is_on,
                'status': st_txt}
    if chat.get('type') == 'group':
        muted_set = {m.lower() for m in chat.get('muted', [])}
        member_profiles = []
        for mid in chat.get('member_ids', []):
            u_rec = users.get(mid)
            if not u_rec:
                continue
            try:
                pu = db.load_user_state(mid, merge_defaults, DEFAULT_STATE).get('user', {})
            except Exception:
                pu = {}
            uname = u_rec['username']
            member_profiles.append({
                'username': uname,
                'name': pu.get('name') or u_rec.get('name') or uname.lstrip('@'),
                'avatar_image': pu.get('avatar_image', ''),
                'avatar_emoji': pu.get('avatar_emoji', ''),
                'online': presence_info(mid)[0],
                'status_text': presence_info(mid)[1],
                'is_admin': uname.lower() in CREATOR_USERNAMES,
                'is_creator': uname.lower() in CREATOR_USERNAMES,
                'is_muted': uname.lower() in muted_set,
            })
        gid_num = -1002245194617 if chat.get('id') == COMMUNITY_CHAT_ID else -1001000000000 - (abs(hash(chat.get('id', ''))) % 900000000)
        g_link = 't.me/chat' if chat.get('id') == COMMUNITY_CHAT_ID else f't.me/{chat.get("id", "group")}'
        return {
            **chat,
            'members': peers,
            'messages': messages,
            'member_profiles': member_profiles,
            'group_id': gid_num,
            'group_link': g_link,
        }
    return {**chat, 'members': peers, 'messages': messages}


def merged_chats(state, uid):
    comm = ensure_community_chat()
    users = db.registered_users()
    all_uids = list(users.keys())
    if set(comm.get('member_ids', [])) != set(all_uids):
        comm['member_ids'] = all_uids
        comm['members'] = [u['username'] for u in users.values()]
        db.save_shared_chat(comm)
    users = db.registered_users()
    shared = [chat_view(c, uid, users) for c in db.shared_chats_for(uid)]
    shared_ids = {c['id'] for c in shared}
    shared_dm_pairs = {
        tuple(sorted(m.lower() for m in c.get('members', [])))
        for c in shared if c.get('type') == 'dm'
    }
    local = []
    for c in state.get('chats', []):
        if c['id'] in shared_ids:
            continue
        if c.get('type') == 'dm':
            pair = tuple(sorted(m.lower() for m in c.get('members', [])))
            if pair in shared_dm_pairs:
                continue
        local.append(c)
    return shared + local


def state_response(state, auth_user):
    listings = [
        {**lot, 'collection_floor': GIFT_FLOORS.get(lot.get('item', {}).get('slug'))}
        if lot.get('kind') == 'gift' else lot
        for _, lot in shared_listings()
    ]
    return {
        **state,
        'authenticated': True,
        'auth_user': auth_user,
        'phone': db.phone_settings(auth_user['id']),
        'available_gifts': list_gift_slugs(),
        'upgrade_number_min': NUMBER_MIN_VALUE,
        'market_listings': listings,
        'regular_gifts': regular_gift_inventory(state),
        'chats': merged_chats(state, auth_user['id']),
    }


def shared_listings():
    return [(seller_id, lot) for seller_id, account in db.all_user_states().items()
            for lot in account.get('listings', [])]


def owns_asset(state, kind, title):
    key = item_key(kind, title)
    return any(item_key(kind, asset_title(item)) == key for item in state[LOT_BUCKETS[kind]]) or any(
        lot.get('kind') == kind and item_key(kind, lot['title']) == key for lot in state['listings']
    )


def parse_amount(value, decimals=2):
    amount = float(value)
    if not math.isfinite(amount) or amount < 0 or round(amount, decimals) != amount:
        raise ValueError('Invalid amount')
    return amount


def asset_title(item):
    return item.get('title') or item.get('number') or item.get('name')


RARE_NFT_USERNAMES = [
    '@a', '@x', '@z', '@q', '@v', '@k', '@m', '@ai', '@tg', '@gm', '@gn', '@ton', '@vip', '@ceo', '@god', '@dev',
    '@btc', '@eth', '@sol', '@nft', '@lux', '@zen', '@ace', '@neo', '@max', '@pro', '@red', '@ice', '@sky', '@fox',
    '@cat', '@dog', '@win', '@top', '@hot', '@raw', '@bit', '@pay', '@gem', '@orb', '@arc', '@ash', '@dex', '@dao',
    '@bot', '@app', '@web', '@net', '@lab', '@hub', '@box', '@key', '@eye', '@sun', '@ray', '@air', '@bio', '@ego',
    '@era', '@fan', '@fly', '@fun', '@gas', '@gpu', '@joy', '@law', '@mad', '@man', '@mix', '@mod', '@new', '@now',
    '@odd', '@old', '@one', '@owl', '@pet', '@pop', '@pub', '@run', '@sea', '@set', '@sin', '@six', '@ten', '@two',
    '@use', '@van', '@war', '@way', '@who', '@why', '@yes', '@you', '@zero', '@void', '@null', '@onyx', '@apex', '@aura',
    '@nova', '@star', '@moon', '@mars', '@zeus', '@odin', '@thor', '@loki', '@ares', '@hades', '@atlas', '@titan',
    '@omega', '@alpha', '@sigma', '@delta', '@theta', '@prime', '@elite', '@royal', '@crown', '@ghost', '@shadow',
    '@phantom', '@blade', '@viper', '@cobra', '@tiger', '@wolf', '@hawk', '@eagle', '@dragon', '@phoenix', '@hydra',
    '@kraken', '@cyber', '@pixel', '@glitch', '@vapor', '@astro', '@orbit', '@pulse', '@spark', '@flash', '@storm',
    '@frost', '@blaze', '@flame', '@inferno', '@venom', '@toxic', '@savage', '@rebel', '@rogue', '@saint', '@devil',
    '@angel', '@demon', '@magic', '@mystic', '@crypto', '@whale', '@bull', '@bear', '@hodl', '@wagmi', '@degen',
    '@rekt', '@pump', '@mint', '@drop', '@rare', '@epic', '@myth', '@gold', '@silver', '@diamond', '@ruby', '@emerald',
    '@sapphire', '@pearl', '@jade', '@amber', '@coral', '@ivory', '@ebony', '@cobalt', '@crimson', '@scarlet', '@violet',
    '@indigo', '@cyan', '@azure', '@teal', '@lime', '@neon', '@laser', '@prism', '@nexus', '@vortex', '@matrix',
    '@vector', '@vertex', '@zenith', '@summit', '@peak', '@quest', '@loot', '@boss', '@hero', '@knight', '@ninja',
    '@samurai', '@ronin', '@shogun', '@sensei', '@hacker', '@coder', '@rich', '@cash', '@bank', '@vault', '@safe',
    '@trust', '@pure', '@true', '@real', '@just', '@only', '@ever', '@more', '@best', '@fast', '@high', '@deep',
    '@dark', '@cold', '@wild', '@free', '@open', '@live', '@play', '@game', '@meta', '@omni', '@hyper', '@ultra',
    '@super', '@mega', '@giga', '@tera', '@nano', '@pico', '@core', '@node', '@link', '@sync', '@warp', '@flux',
    '@rift', '@halo', '@echo', '@wave', '@tide', '@wind', '@rain', '@snow', '@bolt', '@volt', '@watt', '@atom',
    '@ion', '@quark', '@boson', '@photon', '@luna', '@solis', '@terra', '@gaia', '@chronos', '@cosmos', '@nebula',
    '@quasar', '@pulsar', '@comet', '@meteor', '@pluto', '@saturn', '@jupiter', '@venus', '@mercury', '@neptune',
    '@orion', '@lyra', '@draco', '@vega', '@sirius', '@rigel', '@altair', '@polaris', '@krypton', '@argon', '@xenon',
    '@chrome', '@bronze', '@obsidian', '@cipher', '@durov', '@fomo', '@moonboy', '@pepe', '@frog', '@shiba', '@doge', '@lambo'
]


def pick_rare_nft_username(taken_unames):
    pool = [u for u in RARE_NFT_USERNAMES if u.lower() not in taken_unames]
    if pool:
        return random.choice(pool)
    c1, v1 = 'bcdfghjklmnprstvwxz', 'aeiouy'
    while True:
        cand = '@' + random.choice(c1) + random.choice(v1) + random.choice(c1) + random.choice(v1)
        if cand.lower() not in taken_unames:
            return cand


def new_upgrade_target(kind, taken, value, previous_slug=None):
    taken_gifts, taken_nums, taken_unames = taken
    if kind == 'number':
        while True:
            title = f'+888 {random.randint(1000, 9999)} {random.randint(1000, 9999)}'
            if item_key(kind, title) not in taken_nums:
                return {'title': title, 'thumb': '/img/case-reward-number.png'}
    if kind == 'username':
        title = pick_rare_nft_username(taken_unames)
        return {'title': title, 'thumb': '/img/case-reward-username.png'}
    available = [slug for slug in list_gift_slugs() if GIFT_FLOORS.get(slug, 0) >= value]
    if not available:
        return None
    nearest = min(GIFT_FLOORS[slug] for slug in available)
    choices = [slug for slug in available if GIFT_FLOORS[slug] <= nearest * 1.10]
    slug = random.choice([slug for slug in choices if slug != previous_slug] or choices)
    label = slug_to_title(slug)
    while True:
        title = f'{label} #{random.randint(1, 9999)}'
        if title.lower() not in taken_gifts:
            break
    backdrop = random.choice(GIFT_BACKDROPS)
    return {
        'slug': slug, 'title': title, 'model': random.choice(GIFT_MODELS),
        'backdrop': backdrop, 'backdrop_bg': BACKDROP_STYLES[backdrop], 'thumb': gift_thumb(slug),
        'price': GIFT_FLOORS[slug], 'collection_floor': GIFT_FLOORS[slug],
    }


def upgrade_target_taken(kind, title, taken):
    gifts, numbers, usernames = taken
    if kind == 'number':
        return item_key(kind, title) in numbers
    if kind == 'username':
        return title.lower() in usernames
    return title.lower() in gifts


RESERVED_USERNAMES = {'@fragmentdealerbot', '@lowballbuyerbot', '@fragment', '@wallet', '@system', '@support'}


def is_username_taken(state, username, current=None, allow_owned=True):
    uname_low = ('@' + username.lstrip('@')).lower()
    cur_low = (current or '').lower()
    if uname_low == cur_low:
        return False
    if uname_low in RESERVED_USERNAMES:
        return True
    if uname_low in db.all_registered_usernames():
        return True
    if any(a.get('username', '').lower() == uname_low for a in state.get('accounts', [])):
        return True
    if uname_low == state.get('user', {}).get('username', '').lower():
        return True
    key = item_key('username', uname_low)
    if key in {item_key('username', s) for s in catalog_lots('username')}:
        return True
    owned_unames = {u.get('name', '').lower() for u in state.get('owned_usernames', [])}
    issued = any(key in account.get('issued_identifiers', {}).get('username', [])
                 for account in db.all_user_states().values())
    if (issued or key in state.get('issued_identifiers', {}).get('username', [])) and not (allow_owned and uname_low in owned_unames):
        return True
    return False


def rename_profile(state, username):
    username = '@' + username.lstrip('@')
    current = state['user']['username'].lower()
    if not re.fullmatch(r'@[a-zA-Z0-9_]{1,32}', username):
        return 'Некорректный @username'
    accounts = state['accounts']
    if is_username_taken(state, username, current=current, allow_owned=True):
        return f'Юзернейм {username} уже занят'
    state['user']['username'] = username
    uid = getattr(REQUEST_CTX, 'user_id', None)
    if uid:
        db.update_user_username(uid, username)
    for account in accounts:
        if account['username'].lower() == current:
            account['username'] = username
    for chat in state['chats']:
        if 'members' in chat:
            chat['members'] = [username if member.lower() == current else member for member in chat['members']]
        for message in chat['messages']:
            if message.get('from', '').lower() == current:
                message['from'] = username
    for listing in state['listings']:
        if listing.get('seller', '').lower() == current:
            listing['seller'] = username
    return None



GIFT_FLOORS = json.loads((ROOT / 'data' / 'gift-floors.json').read_text(encoding='utf-8'))['floor_ton']
DAILY_CASE_BONUS = (0.25, 0.75)
STAR_TON_RATE = 0.015
GIFT_UPGRADE_MODELS = {
    'aurora': 'Аврора', 'sapphire': 'Сапфир', 'ember': 'Янтарь',
    'opal': 'Опал', 'night': 'Лунный свет',
}
GIFT_UPGRADE_SYMBOLS = (('Комета', '✷'), ('Грань', '◆'), ('Искра', '✦'), ('Орбита', '◈'), ('Орнамент', '❖'))


def regular_gift_quote(slug):
    floor = GIFT_FLOORS.get(slug)
    if floor is None or gift_thumb(slug) == '/img/fragment_icon.svg':
        return None
    buy_stars = min(250, max(15, 5 * math.ceil(floor * 0.20 / (5 * STAR_TON_RATE))))
    total_stars = 5 * math.ceil(floor * 1.05 / (5 * STAR_TON_RATE))
    return {
        'slug': slug, 'title': gift_collection_names().get(slug) or slug_to_title(slug),
        'thumb': gift_thumb(slug), 'buy_stars': buy_stars,
        'upgrade_stars': max(25, total_stars - buy_stars),
    }


def regular_gift_inventory(state):
    gifts = []
    for gift in state['regular_gifts']:
        if quote := regular_gift_quote(gift['slug']):
            gifts.append({**gift, **quote})
    return gifts


def update_gift_valuations(state):
    for gift in state['owned_gifts']:
        floor = GIFT_FLOORS.get(gift.get('slug'))
        if floor is not None:
            gift['price'] = floor
            gift['collection_floor'] = floor


def gift_thumb(slug):
    if re.fullmatch(r'[a-zA-Z0-9_-]+', slug) and (ROOT / 'file' / 'gifts' / slug / 'thumb.webp').is_file():
        return f'/file/gifts/{slug}/thumb.webp'
    return '/img/fragment_icon.svg'


def gift_floor_label(slug):
    floor = GIFT_FLOORS.get(slug)
    if floor is None:
        return ''
    return f'от {floor:,.2f}'.rstrip('0').rstrip('.').replace(',', ' ').replace('.', ',') + ' TON'


def get_taken_sets(state, exclude_offer_id=None):
    gifts = {x.get('title', '').lower() for x in state.get('owned_gifts', [])}
    global_issued = db.all_issued_identifiers()
    issued = state['issued_identifiers']
    nums = set(issued['number']) | set(global_issued.get('number', ()))
    unames = {'@' + name for name in (set(issued['username']) | set(global_issued.get('username', ())))}
    nums.update(item_key('number', slug) for slug in catalog_lots('number'))
    unames.update('@' + item_key('username', slug) for slug in catalog_lots('username'))
    unames.update(a.get('username', '').lower() for a in state.get('accounts', []))
    unames.update(db.all_registered_usernames())
    unames.add(state['user']['username'].lower())
    for lst in state.get('listings', []):
        t = lst.get('title', '')
        k = lst.get('kind')
        if k == 'gift':
            gifts.add(t.lower())
        elif k == 'number':
            nums.add(re.sub(r'\D', '', t))
        elif k == 'username':
            unames.add(t.lower())
    for account in db.all_user_states().values():
        ledger = account.get('issued_identifiers', {})
        nums.update(ledger.get('number', ()))
        unames.update('@' + name for name in ledger.get('username', ()))
        gifts.update(item['title'].lower() for item in account.get('owned_gifts', []) if item.get('title'))
        for lot in account.get('listings', []):
            k = lot.get('kind')
            t = lot.get('title', '')
            if k == 'gift' and t:
                gifts.add(t.lower())
            elif k == 'number' and t:
                nums.add(re.sub(r'\D', '', t))
            elif k == 'username' and t:
                unames.add(t.lower())
        for offer_id, offer in account.get('bot_offers', {}).items():
            if exclude_offer_id and offer_id == exclude_offer_id:
                continue
            k = offer.get('kind')
            t = offer.get('title', '')
            if k == 'gift' and t:
                gifts.add(t.lower())
            elif k == 'number' and t:
                nums.add(re.sub(r'\D', '', t))
            elif k == 'username' and t:
                unames.add(t.lower())
    return gifts, nums, unames


def update_issued_identifiers(state, include_history=False):
    ledger = state.setdefault('issued_identifiers', {})
    issued = {kind: set(ledger.get(kind, [])) for kind in ('number', 'username')}
    for kind, field in (('number', 'number'), ('username', 'name')):
        issued[kind].update(item_key(kind, item[field]) for item in state[LOT_BUCKETS[kind]] if item.get(field))
    for listing in state['listings']:
        kind = listing.get('kind')
        if kind in issued and listing.get('title'):
            issued[kind].add(item_key(kind, listing['title']))
    if include_history:
        for entry in state['history']:
            action = entry.get('action', '')
            match = re.fullmatch(
                r'(?:Case Drop \[[^]]+\]: |Upgrader WIN [^:]+: .* -> |Upgrader LOST [^:]+: |'
                r'Bot Buy: |P2P Buy: |Purchased |Sold to BuyerBot: |Transferred )'
                r'(@[A-Za-z0-9_]{1,32}|\+888[\d ()-]+)(?: [^\w]* @[^ ]+)?', action,
            )
            if match:
                label = match[1].strip()
                kind = 'username' if label.startswith('@') else 'number'
                issued[kind].add(item_key(kind, label))
    for kind, keys in issued.items():
        ledger[kind] = sorted(keys - {''})

def list_gift_slugs():
    gifts_dir = ROOT / 'file' / 'gifts'
    if not gifts_dir.exists():
        return []
    return sorted(path.name for path in gifts_dir.iterdir() if (path / 'thumb.webp').is_file())


@lru_cache(maxsize=1)
def gift_collection_names():
    source = (ROOT / 'gifts.html').read_text(encoding='utf-8')
    return {
        slug: html.unescape(name).strip()
        for name, slug in re.findall(r'data-keywords="([^"]+)" data-value="([a-z0-9_-]+)"', source)
    }


def build_all_cases():
    available_gifts = [slug for slug in list_gift_slugs() if slug in GIFT_FLOORS]
    ranked_gifts = sorted(available_gifts, key=GIFT_FLOORS.__getitem__, reverse=True)
    premium_gifts = ranked_gifts[:41]
    cases = [{
        'id': 'imperial_reserve', 'cat': 'special', 'name': 'Имперский резерв',
        'price': math.ceil(max(GIFT_FLOORS.values()) / 80) * 100 + 900, 'pinned': True,
        'desc': 'Топ коллекций, анонимные номера и редкие юзернеймы', 'thumb': gift_thumb(ranked_gifts[0]),
        'gift_slugs': ranked_gifts[:5], 'reward_weights': {'gift': 70, 'number': 20, 'username': 10},
        'gift_weights': dict(zip(ranked_gifts[:5], (50, 20, 12, 10, 8))),
    }, {
        'id': 'mellstroy', 'cat': 'special', 'name': 'Mellstroy', 'price': 390, 'pinned': True,
        'desc': 'Plush Pepe и ещё 40 коллекционных подарков', 'thumb': gift_thumb('plushpepe'),
        'gift_slugs': premium_gifts, 'reward_weights': {'gift': 100},
        'gift_weights': {slug: 80 if slug == 'plushpepe' else 248 for slug in premium_gifts},
    }]
    daily_gifts = ('chillflame', 'bdaycandle', 'candycane', 'gingercookie', 'homemadecake')
    cases.append({
        'id': 'daily', 'cat': 'special', 'name': 'Daily Free Case', 'price': 0,
        'desc': 'Бонус TON или один из пяти недорогих подарков', 'thumb': gift_thumb('candycane'),
        'gift_slugs': daily_gifts, 'reward_weights': {'ton': 99, 'gift': 1}, 'ton_range': DAILY_CASE_BONUS,
    })
    themes = (
        # ID, name, opening price, cover, floor limits, +888 chance, username chance, pinned
        ('neon_jackpot', 'Неоновый куш', 14, 'lightsword', (6, 11), 0, 0, True),
        ('three_keys', 'Три ключа', 45, 'inputkey', (8, 28), 0, 5, True),
        ('velvet_vault', 'Бархатный сейф', 115, 'eternalrose', (25, 105), 0, 15, True),
        ('signal_888', 'Сигнал 888', NUMBER_CASE_MIN, 'astralshard', (45, 520), 20, 20, True),
        ('legend_archive', 'Архив легенд', 1800, 'durovscap', (110, 1780), 15, 20, True),
        ('starter', 'Starter Box', 10, 'jackinthebox', (6, 8), 0, 0, False),
        ('cyber', 'Cyber Neon', 30, 'lightsword', (9, 26), 0, 0, False),
        ('obsidian', 'Obsidian Case', 75, 'crystalball', (18, 65), 0, 0, False),
        ('diamond', 'Diamond Vault', 150, 'iongem', (45, 125), 0, 12, False),
        ('void', 'Void Case', 400, 'scaredcat', (90, 370), 0, 20, False),
        ('gold', 'Royal Gold', 1200, 'heroichelmet', (140, 1000), 15, 15, False),
        ('mythic', 'Mythic Founder', 2500, 'algorithmcup', (220, 3000), 20, 15, False),
        ('blackhole', 'Black Hole 1/1', 2600, 'heartlocket', (300, 1800), 25, 20, False),
        ('satoshi', 'Satoshi Genesis', 6200, 'plushpepe', (850, math.inf), 25, 20, False),
    )
    for case_id, name, price, cover, (min_floor, max_floor), numbers, usernames, pinned in themes:
        pool = [slug for slug in ranked_gifts if min_floor <= GIFT_FLOORS[slug] <= max_floor]
        if not pool:
            continue
        weights = {'gift': 100 - numbers - usernames}
        descriptions = ['NFT-подарки']
        if usernames:
            weights['username'] = usernames
            descriptions.append('юзернеймы')
        if numbers:
            weights['number'] = numbers
            descriptions.append('анонимные номера')
        cases.append({
            'id': case_id, 'cat': 'special', 'name': name, 'price': price, 'pinned': pinned,
            'desc': ', '.join(descriptions), 'thumb': gift_thumb(cover if cover in pool else pool[0]),
            'gift_slugs': pool, 'reward_weights': weights,
        })
    collection_names = gift_collection_names()
    for idx, slug in enumerate(available_gifts):
        title = collection_names.get(slug) or slug_to_title(slug)
        floor = GIFT_FLOORS[slug]
        bg = BACKDROP_STYLES[GIFT_BACKDROPS[idx % len(GIFT_BACKDROPS)]]
        cases.append({
            'id': f'gift_{slug}', 'cat': 'gift', 'slug': slug, 'name': f'{title} Case',
            'price': math.ceil(floor / 0.8), 'gift_floor': floor,
            'desc': f'Коллекция {title} со случайным фоном',
            'bg': bg, 'thumb': gift_thumb(slug),
        })
    num_themes = ['000X', '777', '888', 'Mirror', 'VIP', 'Alpha', 'Zero', 'Diamond', 'Royal', 'Ghost', 'Gold']
    for i in range(1, 56):
        th = num_themes[i % len(num_themes)]
        bg = BACKDROP_STYLES[GIFT_BACKDROPS[(i * 3) % len(GIFT_BACKDROPS)]]
        cases.append({
            'id': f'num_{i}', 'cat': 'number', 'name': f'+888 {th} #{i}',
            'price': NUMBER_CASE_MIN + (i - 1) * 65, 'desc': 'Кейс анонимных номеров +888',
            'bg': bg, 'thumb': ''
        })
    tag_themes = ['3-Char', '4-Char', 'Crypto', 'TON', 'OG', 'Short', 'Brand', 'Rare', 'Vip', 'Elite', 'Cyber']
    for i in range(1, 56):
        th = tag_themes[i % len(tag_themes)]
        bg = BACKDROP_STYLES[GIFT_BACKDROPS[(i * 5) % len(GIFT_BACKDROPS)]]
        cases.append({
            'id': f'tag_{i}', 'cat': 'username', 'name': f'@{th} Tag #{i}',
            'price': 90 + i * 55, 'desc': 'Кейс редких NFT-юзернеймов',
            'bg': bg, 'thumb': ''
        })
    return cases

def slug_to_title(slug):
    return re.sub(r'([a-z])([A-Z])', r'\1 \2', slug).replace('-', ' ').title()


def item_key(kind, label):
    if kind == 'number':
        return re.sub(r'\D', '', label)
    if kind == 'username':
        return label.lower().lstrip('@')
    return re.sub(r'[^a-z0-9#]', '', label.lower())


def collection_gift(slug, index):
    seed = sum(map(ord, slug))
    return {
        'type': 'gift', 'slug': slug, 'title': f'{slug_to_title(slug)} #{index * 17 + seed % 13}',
        'price': GIFT_FLOORS[slug], 'collection_floor': GIFT_FLOORS[slug],
        'model': GIFT_MODELS[(index + len(slug)) % len(GIFT_MODELS)],
        'backdrop': GIFT_BACKDROPS[(index * 3 + len(slug)) % len(GIFT_BACKDROPS)],
        'thumb': gift_thumb(slug),
    }


@lru_cache(maxsize=None)
def catalog_lots(kind):
    source = (ROOT / LOT_FILES[kind]).read_text(encoding='utf-8')
    lots = {}
    labels = {}
    for slug, card in re.findall(rf'<a href="/{kind}/([^"?]+)(?:\?[^\"]*)?"[^>]*>(.*?)</a>', source, re.S):
        price = re.search(r'class="[^\"]*\bicon-ton[^\"]*">\s*([\d,.]+)', card)
        if kind != 'gift':
            label = re.search(r'class="table-cell-value tm-value">([^<]+)', card)
            if label:
                labels[slug.lower()] = html.unescape(label[1]).strip()
        if not price:
            continue
        lot = {'type': kind, 'price': parse_amount(price[1].replace(',', ''))}
        if kind == 'gift':
            collection, _, number = slug.rpartition('-')
            label = re.search(r'class="item-name">([^<]+)', card)
            lot.update(slug=collection, title=f'{html.unescape(label[1])} #{number}',
                       model='Collectible', backdrop='Onyx Black', thumb=gift_thumb(collection),
                       sold='tm-status-unavail' in card)
            if collection in GIFT_FLOORS and not lot['sold']:
                lot['price'] = GIFT_FLOORS[collection]
        lots[slug.lower()] = lot
    for slug, title in labels.items():
        if slug in lots:
            lots[slug]['title'] = title
    return lots


def resolve_lot(kind, slug, state):
    slug = slug.lower()
    lot = dict(catalog_lots(kind).get(slug, {}))
    if kind == 'username':
        title = lot.get('title', '@' + slug)
    elif kind == 'number':
        title = lot.get('title', f'+{slug[:3]} {slug[3:7]} {slug[7:]}'.strip())
    else:
        collection, _, number = slug.rpartition('-')
        title = lot.get('title', f'{slug_to_title(collection)} #{number}')

    key = item_key(kind, title)
    for _, listing in shared_listings():
        if listing['kind'] == kind and item_key(kind, listing['title']) == key:
            return {**listing['item'], 'type': kind, 'title': listing['title'], 'price': listing['price'], 'listed': True}
    for item in state[LOT_BUCKETS[kind]]:
        label = item.get('name') or item.get('number') or item['title']
        if item_key(kind, label) == key:
            return {**item, 'type': kind, 'title': label, 'owned': True}
    global_issued = db.all_issued_identifiers().get(kind, ())
    if lot and (key in state['issued_identifiers'].get(kind, ()) or key in global_issued):
        lot['sold'] = True
    elif lot:
        for account in db.all_user_states().values():
            if key in account.get('issued_identifiers', {}).get(kind, ()):
                lot['sold'] = True
                break
    return {**lot, 'title': title} if lot else None


def match_lot_path(path):
    return re.fullmatch(r'/(username)/(@?[a-zA-Z0-9_]{1,32})/?|/(number)/(888[0-9]{4,8})/?|/(gift)/([a-zA-Z0-9_-]{1,80}-[0-9]{1,12})/?', path)


def render_shell(title, active_tab, main_html):
    def cls(name):
        return 'tm-header-tab tab-active' if active_tab == name else 'tm-header-tab'

    return f'''<!DOCTYPE html>
<html class="header-tabs">
<head>
  <meta charset="utf-8">
  <title>{title} — Fragment</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <link rel="shortcut icon" href="/img/fragment.ico" type="image/x-icon" />
  <link href="/css/font-roboto.css?1" rel="stylesheet" type="text/css">
  <link href="/css/bootstrap.min.css?3" rel="stylesheet">
  <link href="/css/bootstrap-extra.css?2" rel="stylesheet">
  <link href="/css/auction.css?114" rel="stylesheet">
</head>
<body class="emoji_image no-transition">
  <div id="aj_content">
    <header class="tm-header with-tabs">
      <div class="tm-header-logo">
        <a href="/" class="tm-logo js-header-logo js-logo js-random-logo js-logo-hoverable">
          <i class="tm-logo-icon js-logo-icon"></i>
          <i class="tm-logo-text"></i>
        </a>
      </div>
      <div class="tm-header-body">
        <div class="tm-header-tabs-wrap">
          <div class="tm-header-tabs tm-x-scrollable js-x-scrollable">
            <a href="/" class="{cls('usernames')}">Usernames</a>
            <a href="/numbers" class="{cls('numbers')}">Numbers</a>
            <a href="/gifts" class="{cls('gifts')}">Gifts</a>
            <a href="/stars" class="{cls('stars')}">Stars</a>
            <a href="/premium" class="{cls('premium')}">Premium</a>
            <a href="/cases" class="{cls('cases')}">Cases</a>
            <a href="/ads" class="{cls('ads')}">Ads</a>
          </div>
        </div>
      </div>
      <div class="tm-header-actions tm-header-actions-wide"></div>
    </header>
    {main_html}
  </div>
  <script src="/js/jquery.min.js?1"></script>
  <script src="/js/bootstrap.min.js"></script>
  <script src="/js/local-clone.js"></script>
</body>
</html>'''


def render_gift_directory(source):
    def show_floor(match):
        slug, card = match.group(1), match.group(0)
        floor = gift_floor_label(slug)
        if not floor:
            return card
        card = card.replace('<div class="tm-main-filters-count">0</div>',
                            f'<div class="tm-main-filters-count">{floor}</div>')
        return re.sub(r'(class="tm-popup-filters-desc">[^<]+)', rf'\g<1> · {floor}', card)

    return re.sub(r'<a href="/gifts/([a-z0-9_-]+)"[^>]*>.*?</a>', show_floor, source, flags=re.S)


def render_gift_collection(slug):
    title = slug_to_title(slug)
    thumb = gift_thumb(slug)

    cards_html = []
    floor = gift_floor_label(slug)
    for _, listing in shared_listings():
        if listing.get('kind') != 'gift':
            continue
        it = listing.get('item', {})
        if it.get('slug') != slug:
            continue
        ltitle = listing.get('title', '')
        num = ltitle.split('#')[-1] if '#' in ltitle else '1'
        price = listing.get('price', 0)
        model = it.get('model', 'Classic')
        backdrop = it.get('backdrop', 'Midnight')
        traits = ' · '.join(value for value in (model, backdrop, it.get('symbol')) if value)
        bg_css = BACKDROP_STYLES.get(backdrop, '')
        cards_html.append(f'''
        <a href="/gift/{slug}-{num}" class="tm-grid-item">
          <div class="tm-grid-item-content">
            <div class="tm-grid-item-photo-wrap" style="background:{bg_css};border-radius:10px;padding:6px;">
              <img src="{thumb}" alt="{html.escape(ltitle)}" loading="lazy" style="width:100%;max-width:140px;height:140px;object-fit:contain;margin:10px auto;display:block;" />
            </div>
            <div class="tm-grid-item-title">{html.escape(ltitle)}</div>
            <div class="tm-grid-item-desc" style="font-size:12px;color:#8c9aa9;margin:4px 0 8px;">{html.escape(traits)}</div>
            <div class="tm-grid-item-price" style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
              <span class="icon-before icon-ton" style="font-weight:700;">{price}</span>
              <span style="font-size:12px;color:var(--local-accent,#248bda);font-weight:600;">For sale</span>
            </div>
          </div>
        </a>''')
    listed_count = len(cards_html)
    if not cards_html:
        cards_html.append(f'<div style="grid-column:1/-1;text-align:center;padding:48px;color:#8c9aa9;">На маркете в коллекции {html.escape(title)} пока пусто. Откройте <a href="/cases" style="color:#54b2ff;">Кейсы</a> или <a href="/messages" style="color:#54b2ff;">@FragmentDealerBot</a>.</div>')

    main_html = f'''
    <style>
      .local-gift-hero {{ display:flex; align-items:center; gap:20px; padding:24px 0 18px; flex-wrap:wrap; }}
      .local-gift-hero img {{ width:84px; height:84px; border-radius:16px; background:rgba(255,255,255,0.04); padding:8px; object-fit:contain; }}
      .local-gift-grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(210px, 1fr)); gap:14px; margin:18px 0 40px; }}
      .local-gift-grid .tm-grid-item {{ display:block; background:var(--local-card, #1e252d); border:1px solid rgba(255,255,255,0.06); border-radius:12px; padding:14px; color:inherit; text-decoration:none; transition:transform .15s, border-color .15s; }}
      .local-gift-grid .tm-grid-item:hover {{ transform:translateY(-2px); border-color:var(--local-accent, #248bda); }}
      .tm-grid-item-title {{ font-weight:700; font-size:15px; margin-top:6px; }}
    </style>
    <main class="tm-main" style="max-width:1120px;margin:0 auto;padding:0 16px;">
      <div class="local-gift-hero">
        <img src="{thumb}" alt="{title}">
        <div>
          <div style="font-size:13px;color:#8c9aa9;margin-bottom:4px;"><a href="/gifts" style="color:var(--local-accent, #248bda);">&larr; All Collectible Gifts</a></div>
          <h1 style="margin:0;font-size:28px;font-weight:700;">{title}</h1>
          <div style="color:#8c9aa9;font-size:14px;margin-top:4px;">Рыночная цена <strong>{floor or 'нет данных'}</strong> · Объявлений {listed_count}</div>
        </div>
      </div>
      <form class="tm-section tm-main-search-form js-main-search-form" style="margin-bottom:14px;">
        <div class="icon-before icon-search tm-field tm-search-field js-main-search-field">
          <input type="search" class="form-control tm-input tm-search-input" name="query" value="" placeholder="Search {title} by #number, model or backdrop..." autocomplete="off" spellcheck="false" />
          <span class="icon-before icon-search-clear tm-search-clear js-form-clear"></span>
        </div>
      </form>
      <div class="local-gift-grid">{''.join(cards_html)}</div>
    </main>'''
    return render_shell(title, 'gifts', main_html)


def render_lot_page(lot, path):
    item_type = lot['type']
    price = lot['price']
    title = html.escape(lot['title'])
    details = {}
    thumb_html = ''
    if item_type == 'username':
        active_tab, back_href, back_label = 'usernames', '/', 'All Usernames'
        subtitle = 'Telegram Username'
        details['Web3 Address'] = lot['title'].lstrip('@') + '.t.me'
    elif item_type == 'number':
        active_tab, back_href, back_label = 'numbers', '/numbers', 'All Numbers'
        subtitle = 'Anonymous Telegram Number · +888'
    else:
        active_tab = 'gifts'
        slug = lot['slug']
        back_href, back_label = '/gifts/' + html.escape(slug), slug_to_title(html.escape(slug))
        subtitle = 'Collectible Gift'
        details = {'Model': lot['model'], 'Backdrop': lot['backdrop']}
        if lot.get('symbol'):
            details['Узор'] = lot['symbol']
        if floor := gift_floor_label(slug):
            details['Цена коллекции'] = floor
        thumb_html = f'<img src="{gift_thumb(slug)}" alt="{title}" style="width:84px;height:84px;object-fit:contain;">'

    extra_rows = ''.join(
        f'<tr><td>{label}</td><td style="text-align:right;">{html.escape(value)}</td></tr>'
        for label, value in details.items()
    )
    if lot.get('owned'):
        status = 'Уже куплено ✓'
    elif lot.get('listed'):
        status = 'Ваше объявление'
    elif lot.get('sold'):
        status = 'Продано'
    else:
        status = ''
    buy_label = f'Buy / Place Bid ({price:,} TON)'
    disabled = ' disabled' if status else ''
    buy_btn_html = f'<button type="button" id="lot-buy-btn" class="btn btn-primary"{disabled}>{status or buy_label}</button>'
    status_badge_html = status or 'Available'
    meta_json = json.dumps({'lot': path, 'price': price})

    usd_est = int(price * 0.76)
    main_html = f'''
    <main class="tm-main" style="max-width:780px;margin:24px auto 56px;padding:0 16px;">
      <div style="margin-bottom:14px;font-size:13px;"><a href="{back_href}" style="color:var(--local-accent,#248bda);">&larr; {back_label}</a></div>
      <section style="background:var(--local-card,#1e252d);border:1px solid rgba(255,255,255,0.07);border-radius:16px;padding:24px;margin-bottom:18px;">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:18px;">
          <div style="display:flex;align-items:center;gap:18px;">
            {thumb_html}
            <div>
              <h1 style="margin:0;font-size:28px;font-weight:700;">{title}</h1>
              <div style="color:#8c9aa9;font-size:14px;margin-top:4px;">{subtitle}</div>
            </div>
          </div>
          <div style="text-align:right;">
            <div style="font-size:12px;color:#8c9aa9;">Minimum Bid / Price</div>
            <div class="icon-before icon-ton" style="font-size:26px;font-weight:700;">{price:,}</div>
            <div style="font-size:13px;color:#8c9aa9;">~ ${usd_est:,}</div>
          </div>
        </div>
        <div style="display:flex;gap:12px;margin-top:22px;flex-wrap:wrap;align-items:center;">
          {buy_btn_html}
          <a href="/my/assets" class="btn btn-default">Profile</a>
          <span id="lot-buy-status" style="font-size:13px;"></span>
        </div>
      </section>

      <section style="background:var(--local-card,#1e252d);border:1px solid rgba(255,255,255,0.07);border-radius:16px;overflow:hidden;">
        <table class="table tm-table" style="margin:0;">
          <tbody>{extra_rows}
            <tr><td>Status</td><td style="text-align:right;">{status_badge_html}</td></tr>
          </tbody>
        </table>
      </section>
      <script>
        (function () {{
          var payload = {meta_json};
          var btn = document.getElementById('lot-buy-btn');
          var msg = document.getElementById('lot-buy-status');
          var buyLabel = btn.textContent;
          btn.addEventListener('click', function () {{
            btn.disabled = true;
            btn.textContent = 'Processing...';
            fetch('/api/buy', {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json' }},
              body: JSON.stringify(payload)
            }}).then(function (r) {{ return r.json(); }}).then(function (res) {{
              if (res.ok) {{
                if (window.LocalFragmentRefreshHeader) window.LocalFragmentRefreshHeader(res.state);
                btn.textContent = 'Куплено ✓';
                msg.innerHTML = '<span style="color:#4cd964;">Добавлено в <a href="/my/assets" style="color:var(--local-accent,#54b2ff);text-decoration:underline;">профиль</a>!</span>';
              }} else {{
                throw new Error(res.error || 'Ошибка');
              }}
            }}).catch(function (error) {{
              msg.style.color = '#ff5e5e';
              msg.textContent = error.message;
              btn.disabled = false;
              btn.textContent = buyLabel;
            }});
          }});
        }})();
      </script>
    </main>'''
    return render_shell(title, active_tab, main_html)


def cow_multipliers(risks):
    survival = 1.0
    multipliers = []
    for risk in risks:
        survival *= 1 - risk / 100
        multipliers.append(math.floor(94 / survival) / 100)
    return multipliers


def cow_view(game):
    return {key: game[key] for key in ('route', 'lane', 'risks', 'multipliers', 'lane_rewards', 'stake_label')}


def _grant_cow_reward(state, game, reward, now):
    if game['bet_type'] == 'nft':
        slug = reward['slug']
        taken, _, _ = get_taken_sets(state)
        issued = db.all_issued_identifiers()['gift']
        while True:
            title = f'{slug_to_title(slug)} #{random.randint(10000, 999999)}'
            if title.lower() not in taken and item_key('gift', title) not in issued:
                break
        backdrop = random.choice(GIFT_BACKDROPS)
        state['owned_gifts'].insert(0, {'slug': slug, 'title': title, 'model': random.choice(GIFT_MODELS),
            'backdrop': backdrop, 'backdrop_bg': BACKDROP_STYLES[backdrop], 'price': GIFT_FLOORS[slug],
            'thumb': gift_thumb(slug), 'acquired_at': now, 'source': 'Cow Road'})
        state['history'].insert(0, {'time': now, 'action': 'Коровка · ' + title, 'amount': 'NFT'})
        return title
    key, digits = game['balance_key'], game['digits']
    state['user'][key] = round(state['user'].get(key, 0) + reward['amount'], digits)
    state['history'].insert(0, {'time': now, 'action': 'Коровка · выигрыш', 'amount': '+' + reward['label']})
    return reward['label']


TRUSTED_PROXY_IPS = {part.strip() for part in os.getenv('TRUSTED_PROXY_IPS', '').split(',') if part.strip()}


class FragmentHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def signup_source(self):
        source = self.client_address[0]
        # Walk only through explicitly trusted proxies that append the peer address.
        if source in TRUSTED_PROXY_IPS:
            chain = ','.join(self.headers.get_all('X-Forwarded-For', []))
            for hop in reversed(chain.split(',')):
                if source not in TRUSTED_PROXY_IPS:
                    break
                try:
                    source = str(ipaddress.ip_address(hop.strip()))
                except ValueError:
                    break
        return source

    def signup_browser(self):
        cookie = self.headers.get('Cookie', '')
        match = re.search(r'(?:^|;\s*)frag_signup=([0-9a-f]{32})(?:;|$)', cookie)
        return match[1] if match else None

    def retry_later(self, retry, message):
        return self.send_json(429, {'ok': False, 'error': message, 'retry_after': retry}, [('Retry-After', str(retry))])

    def auth_captcha_ok(self, payload):
        challenge = payload.get('captcha_id')
        browser = self.signup_browser()
        return (browser and isinstance(challenge, str) and re.fullmatch(r'[0-9a-f]{32}', challenge)
                and signup_captcha.check(browser, challenge, payload.get('captcha_answer')))

    def chat_send_wait(self, user_id, chat_id, text):
        source = None
        if chat_id == COMMUNITY_CHAT_ID:
            age = db.account_age_seconds(user_id)
            if age < 60:
                return math.ceil(60 - age), 'В общем чате можно писать через минуту после регистрации.'
            if age < 600:
                source = self.signup_source()
                retry = max(
                    signup_captcha.limit('new-chat-user', user_id, 4, 60, record=False),
                    signup_captcha.limit('new-chat-source', source, 8, 60, record=False),
                )
                if retry:
                    return retry, 'Слишком много сообщений от новых аккаунтов. Подождите немного.'
        retry = signup_captcha.limit('chat-user', user_id, 12, 20)
        if retry:
            return retry, 'Сообщения отправляются слишком часто. Подождите немного.'
        if text:
            normalized = ' '.join(unicodedata.normalize('NFKC', text).casefold().split())
            fingerprint = hashlib.sha256(normalized.encode('utf-8')).digest()
            retry = signup_captcha.limit('chat-repeat', (user_id, chat_id, fingerprint), 2, 45)
            if retry:
                return retry, 'Похожее сообщение уже отправлено. Подождите немного.'
        if source is not None:
            signup_captcha.limit('new-chat-user', user_id, 4, 60)
            signup_captcha.limit('new-chat-source', source, 8, 60)
        return None

    def verify_admin_token(self, auth_user):
        if not is_admin_owner(auth_user):
            return False
        tok = (self.headers.get('X-Admin-Token') or '').strip()
        if not tok:
            return False
        rec = ADMIN_TOKENS.get(tok)
        if not rec or rec['uid'] != auth_user['id'] or (time.time() - rec['ts']) > 21600:
            ADMIN_TOKENS.pop(tok, None)
            return False
        return True

    def get_auth_user(self):
        cookie = self.headers.get('Cookie', '')
        m = re.search(r'(?:^|;\s*)frag_session=([a-zA-Z0-9]+)', cookie)
        if not m:
            return None
        u = db.get_session_user(m.group(1))
        if u and u.get('id'):
            LAST_SEEN[u['id']] = time.time()
        return u

    def get_session_token(self):
        cookie = self.headers.get('Cookie', '')
        m = re.search(r'(?:^|;\s*)frag_session=([a-zA-Z0-9]+)', cookie)
        return m.group(1) if m else None

    def send_json(self, code, obj, extra_headers=None):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        use_gz = len(body) > 1024 and 'gzip' in (self.headers.get('Accept-Encoding') or '')
        if use_gz:
            body = gzip.compress(body, compresslevel=4)
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        if use_gz:
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Vary', 'Accept-Encoding')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        p = urllib.parse.urlparse(getattr(self, 'path', '') or '').path
        if p.startswith('/api/'):
            self.send_header('Cache-Control', 'no-store')
        elif p.startswith(('/css/', '/img/', '/file/')):
            self.send_header('Cache-Control', 'public, max-age=86400')
        elif p.startswith('/js/'):
            self.send_header('Cache-Control', 'public, max-age=300')
        super().end_headers()

    def send_html(self, code, html_str):
        preload = '<script>(function(){try{var t=JSON.parse(localStorage.getItem("fragment_local_theme_vars")||"null");if(t){var r=document.documentElement.style;r.setProperty("--local-bg",t.bg);r.setProperty("--local-card",t.card);r.setProperty("--local-accent",t.accent);r.setProperty("--local-accent-ink",t.ink);r.setProperty("--local-theme-light",t.light);r.setProperty("--local-theme-glow",t.glow);r.setProperty("--local-theme-header",t.header);r.setProperty("--bg-color",t.bg);r.backgroundColor=t.bg;}if(localStorage.getItem("frag_view_mode")==="mobile")document.documentElement.classList.add("frag-force-mobile");}catch(e){}})();</script>'
        if '<head>' in html_str and 'fragment_local_theme_vars' not in html_str:
            html_str = html_str.replace('<head>', '<head>' + preload, 1)
        body = html_str.encode('utf-8')
        use_gz = len(body) > 1024 and 'gzip' in (self.headers.get('Accept-Encoding') or '')
        if use_gz:
            body = gzip.compress(body, compresslevel=4)
        self.send_response(code)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        if use_gz:
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Vary', 'Accept-Encoding')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        length = int(self.headers.get('Content-Length', '0') or 0)
        if not 0 < length <= 12 * 1024 * 1024 or self.headers.get_content_type() != 'application/json':
            raise ValueError('Invalid request body')
        return json.loads(self.rfile.read(length).decode('utf-8'))

    def do_GET(self):
        if upload := re.fullmatch(r'/media/music/([0-9a-f]{32})', urllib.parse.urlparse(self.path).path):
            return self.send_music(upload[1])
        auth_user = self.get_auth_user()
        if auth_user and self.path.startswith(('/api/', '/admin')) and db.load_user_state(auth_user['id'], merge_defaults, DEFAULT_STATE)['user'].get('banned'):
            auth_user = None
        REQUEST_CTX.user_id = auth_user['id'] if auth_user else None
        try:
            return self._do_get_inner(auth_user)
        finally:
            REQUEST_CTX.user_id = None

    def do_HEAD(self):
        if upload := re.fullmatch(r'/media/music/([0-9a-f]{32})', urllib.parse.urlparse(self.path).path):
            return self.send_music(upload[1], head_only=True)
        super().do_HEAD()

    def send_music(self, upload_id, head_only=False):
        media = db.music_upload(upload_id)
        if media is None:
            return self.send_error(404)
        mime, data = media
        size = len(data)
        start, end = 0, size - 1
        range_header = self.headers.get('Range')
        if range_header:
            match = re.fullmatch(r'bytes=(\d{0,16})-(\d{0,16})', range_header)
            if match and match[1]:
                start = int(match[1])
                end = min(end, int(match[2])) if match[2] else end
            elif match and match[2]:
                start = max(0, size - int(match[2]))
            else:
                start = size
            if start >= size or end < start:
                self.send_response(416)
                self.send_header('Content-Range', f'bytes */{size}')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
        self.send_response(206 if range_header else 200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-cache')
        if range_header:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.end_headers()
        if not head_only:
            self.wfile.write(data[start:end + 1])

    def receive_music(self, query):
        auth_user = self.get_auth_user()
        if not auth_user:
            return self.send_json(401, {'ok': False, 'error': 'Войдите, чтобы загрузить трек'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_MUSIC_UPLOAD:
            return self.send_json(413, {'ok': False, 'error': 'Размер аудиофайла должен быть от 1 байта до 10 МБ'})
        audio = self.rfile.read(length)
        mime = uploaded_audio_type(audio)
        if len(audio) != length or not mime:
            return self.send_json(400, {'ok': False, 'error': 'Выберите аудиофайл MP3, WAV, OGG, FLAC или M4A'})
        params = urllib.parse.parse_qs(query)
        title = (params.get('title', [''])[0].strip() or 'Мой трек')[:140]
        artist = (params.get('artist', [''])[0].strip() or 'Неизвестный исполнитель')[:140]
        uid = auth_user['id']
        with STATE_LOCK:
            state = db.load_user_state(uid, merge_defaults, DEFAULT_STATE)
            if state['user'].get('banned'):
                return self.send_json(403, {'ok': False, 'error': 'Аккаунт заблокирован'})
            upload_id = uuid.uuid4().hex
            tracks = state['user']['tracks']
            tracks.append({'id': upload_id, 'title': title, 'artist': artist, 'url': '/media/music/' + upload_id, 'upload_id': upload_id})
            state['user']['active_track'] = len(tracks) - 1
            db.save_user_state(uid, state, music=[(upload_id, mime, audio)])
            return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})

    def receive_music_cover(self, query):
        auth_user = self.get_auth_user()
        if not auth_user:
            return self.send_json(401, {'ok': False, 'error': 'Войдите, чтобы добавить обложку'})
        track_id = urllib.parse.parse_qs(query).get('track', [''])[0]
        if not re.fullmatch(r'[0-9a-f]{32}', track_id):
            return self.send_json(400, {'ok': False, 'error': 'Выберите трек'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_MUSIC_COVER:
            return self.send_json(413, {'ok': False, 'error': 'Размер обложки должен быть до 3 МБ'})
        data = self.rfile.read(length)
        mime = uploaded_cover_type(data)
        if len(data) != length or not mime:
            return self.send_json(400, {'ok': False, 'error': 'Выберите изображение JPG, PNG или WebP'})

        uid = auth_user['id']
        with STATE_LOCK:
            state = db.load_user_state(uid, merge_defaults, DEFAULT_STATE)
            if state['user'].get('banned'):
                return self.send_json(403, {'ok': False, 'error': 'Аккаунт заблокирован'})
            track = next((item for item in state['user']['tracks'] if item['id'] == track_id), None)
            if track is None:
                return self.send_json(404, {'ok': False, 'error': 'Трек не найден'})
            cover_id = uuid.uuid4().hex
            changes = [(cover_id, mime, data)]
            if previous := track.get('cover_id'):
                changes.append((previous, None, None))
            track.update(cover_id=cover_id, cover='/media/music/' + cover_id)
            db.save_user_state(uid, state, music=changes)
            return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})

    def _do_get_inner(self, auth_user):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == '/api/auth/me':
            return self.send_json(200, {'ok': True, 'authenticated': bool(auth_user), 'user': auth_user})

        if path == '/api/users':
            reg = db.registered_users()
            all_st = db.all_user_states()
            out = []
            for uid, uinfo in reg.items():
                ust = (all_st.get(uid) or {}).get('user', {})
                likes = ust.get('profile_likes', [])
                out.append({
                    'username': uinfo['username'],
                    'name': ust.get('name') or uinfo['name'],
                    'avatar_emoji': ust.get('avatar_emoji', ''),
                    'avatar_image': ust.get('avatar_image', ''),
                    'premium_months': ust.get('premium_months', 0),
                    'premium_emoji': ust.get('premium_emoji', ''),
                    'likes_count': len(likes),
                })
            return self.send_json(200, {'ok': True, 'users': out})

        if path in ('/admin', '/admin.html'):
            if not is_admin_owner(auth_user):
                return self.send_html(403, '<!doctype html><html><body style="background:#0f151f;color:#ff8a8a;font-family:sans-serif;display:grid;place-items:center;height:100vh;margin:0;"><div><h2>403 · Доступ запрещён</h2><p style="color:#8da2b8;">Эта панель доступна только для @clouder и @owner.</p></div></body></html>')
            target = ROOT / 'admin.html'
            return self.send_html(200, target.read_text(encoding='utf-8'))

        if path == '/api/admin/overview':
            if not self.verify_admin_token(auth_user):
                return self.send_json(403, {'ok': False, 'error': 'Доступ запрещён'})
            users_out = []
            for u_obj in db.registered_users().values():
                ust = db.load_user_state(u_obj['id'], merge_defaults, DEFAULT_STATE)
                uu = ust.get('user', {})
                users_out.append({
                    'id': u_obj['id'],
                    'username': u_obj['username'],
                    'name': uu.get('name') or u_obj['name'],
                    'phone': (db.phone_settings(u_obj['id']) or {}).get('current', ''),
                    'ton_balance': uu.get('ton_balance', 0),
                    'usdt_balance': uu.get('usdt_balance', 0),
                    'stars_balance': uu.get('stars_balance', 0),
                    'coins': {coin: uu.get(meta[0], 0) for coin, meta in BASE_CRYPTO_COINS.items()},
                    'premium_months': uu.get('premium_months', 0),
                    'premium_lifetime': bool(uu.get('premium_lifetime') or int(uu.get('premium_months') or 0) >= 9999),
                    'is_creator': bool(uu.get('is_creator')),
                    'banned': bool(uu.get('banned')),
                    'gifts_count': len(ust.get('owned_gifts', [])),
                    'numbers_count': len(ust.get('owned_numbers', [])),
                    'usernames_count': len(ust.get('owned_usernames', [])),
                })
            return self.send_json(200, {
                'ok': True,
                'users': users_out,
                'currencies': list(BASE_CRYPTO_COINS),
                'collections': [{'slug': slug, 'title': gift_collection_names().get(slug) or slug_to_title(slug)}
                                for slug in list_gift_slugs() if slug in GIFT_FLOORS],
                'listings_count': len(shared_listings()),
                'chats_count': len(db.shared_chats_for(auth_user['id'])),
            })

        if path == '/api/auth/captcha':
            retry = signup_captcha.limit('issue', self.signup_source(), 30, 60)
            if retry:
                return self.retry_later(retry, 'Слишком часто обновляете картинку. Подождите немного.')
            browser = self.signup_browser() or secrets.token_hex(16)
            challenge = signup_captcha.issue(browser)
            if challenge is None:
                return self.retry_later(60, 'Сейчас много запросов. Попробуйте через минуту.')
            cid, img_uri = challenge
            return self.send_json(200, {'ok': True, 'captcha_id': cid, 'image': img_uri}, [
                ('Set-Cookie', f'frag_signup={browser}; Path=/api/auth; HttpOnly; SameSite=Strict; Max-Age=1800')
            ])

        if path == '/api/profile':
            qs = urllib.parse.parse_qs(parsed.query)
            target_u = '@' + (qs.get('username', [''])[0] or '').strip().lstrip('@')
            rec = registered_user(target_u)
            if not rec:
                return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})
            tst = db.load_user_state(rec['id'], merge_defaults, DEFAULT_STATE)
            tu = tst.get('user', {})
            tset = tst.get('settings', {})
            likes = tu.get('profile_likes', [])
            me_id = auth_user['id'] if auth_user else None
            return self.send_json(200, {
                'ok': True,
                'is_self': bool(me_id and me_id == rec['id']),
                'profile': {
                    'username': rec['username'],
                    'name': tu.get('name') or rec['name'],
                    'online': presence_info(rec['id'])[0],
                    'status_text': presence_info(rec['id'])[1],
                    'bio': tu.get('bio', ''),
                    'avatar_emoji': tu.get('avatar_emoji', ''),
                    'avatar_image': tu.get('avatar_image', ''),
                    'profile_bg': tu.get('profile_bg', ''),
                    'theme': tset.get('theme', 'fragment'),
                    'accent': tset.get('accent', ''),
                    'premium_months': tu.get('premium_months', 0),
                    'premium_lifetime': bool(tu.get('premium_lifetime') or int(tu.get('premium_months') or 0) >= 9999),
                    'premium_emoji': tu.get('premium_emoji', ''),
                    'premium_gift': tu.get('premium_gift'),
                    'show_premium_badge': tset.get('show_premium_badge', False),
                    'show_floating_gifts': tset.get('show_floating_gifts', True),
                    'tracks': tu.get('tracks', []),
                    'active_track': tu.get('active_track', 0),
                    'owned_gifts': tst.get('owned_gifts', []) if (me_id and me_id == rec['id']) else ([] if tset.get('hide_gifts') else [g for g in tst.get('owned_gifts', []) if not g.get('hidden')]),
                    'owned_numbers': tst.get('owned_numbers', []) if (me_id and me_id == rec['id']) else ([] if tset.get('hide_numbers') else [n for n in tst.get('owned_numbers', []) if not n.get('hidden')]),
                    'owned_usernames': tst.get('owned_usernames', []) if (me_id and me_id == rec['id']) else ([] if tset.get('hide_usernames') else [u_item for u_item in tst.get('owned_usernames', []) if not u_item.get('hidden')]),
                    'hide_gifts': bool(tset.get('hide_gifts')),
                    'hide_numbers': bool(tset.get('hide_numbers')),
                    'hide_usernames': bool(tset.get('hide_usernames')),
                    'wallet': tu.get('wallet', ''),
                    'is_creator': rec['username'].lower() in CREATOR_USERNAMES,
                    'likes_count': len(likes),
                    'liked_by_me': bool(me_id and me_id in likes),
                }
            })

        if path == '/api/cases':
            return self.send_json(200, {'ok': True, 'cases': build_all_cases()})

        if path == '/api/gifts/regular':
            catalog = [quote for slug in GIFT_FLOORS if (quote := regular_gift_quote(slug))]
            catalog.sort(key=lambda gift: (gift['buy_stars'], gift['title']))
            return self.send_json(200, {'ok': True, 'gifts': catalog})

        if path == '/api/rates':
            rates, changes = get_rates_snapshot()
            return self.send_json(200, {'ok': True, 'rates': rates, 'changes': changes})

        if path == '/api/state':
            if not auth_user:
                return self.send_json(200, {
                    'authenticated': False,
                    'auth_user': None,
                    'user': {'name': 'Гость', 'username': '@guest', 'ton_balance': 0, 'usdt_balance': 0, 'stars_balance': 0},
                    'settings': {'theme': 'fragment_dark', 'accent': '#248bda'},
                    'owned_gifts': [], 'regular_gifts': [], 'owned_numbers': [], 'owned_usernames': [],
                    'listings': [], 'history': [], 'chats': [],
                    'available_gifts': list_gift_slugs(),
                    'upgrade_number_min': NUMBER_MIN_VALUE,
                })
            state = load_state()
            return self.send_json(200, state_response(state, auth_user))

        if path == '/api/messenger':
            if not auth_user:
                return self.send_json(401, {'ok': False, 'error': 'Требуется вход или регистрация'})
            state = load_state()
            qs = urllib.parse.parse_qs(parsed.query)
            me = (qs.get('me', [state['user']['username']])[0] or '@dj').strip().lower()
            if not me.startswith('@'):
                me = '@' + me
            visible_chats = []
            for c in merged_chats(state, auth_user['id']):
                members = [m.lower() for m in c.get('members', [])]
                if not members or me in members or c['id'] == 'general' or auth_user['id'] in c.get('member_ids', []):
                    now_ts = time.time()
                    t_map = TYPING_STATUS.get(c['id'], {})
                    typing_users = [v['username'] for t_uid, v in list(t_map.items()) if t_uid != auth_user['id'] and now_ts - v['ts'] < 4.0]
                    c_copy = dict(c)
                    c_copy['typing'] = typing_users
                    visible_chats.append(c_copy)
            su = state.get('user', {})
            sset = state.get('settings', {})
            me_profile = {
                'username': su.get('username', me),
                'name': su.get('name', me.lstrip('@')),
                'avatar_image': su.get('avatar_image', ''),
                'avatar_emoji': su.get('avatar_emoji', ''),
                'premium_months': su.get('premium_months', 0),
                'premium_emoji': su.get('premium_emoji', ''),
                'premium_gift': su.get('premium_gift'),
                'show_premium_badge': sset.get('show_premium_badge', True),
                'is_creator': bool(su.get('is_creator')),
            }
            profiles_map = {me.lower(): me_profile}
            seen_u = {me.lower()}
            for c_item in visible_chats:
                for m_item in (c_item.get('messages') or []):
                    sender = str(m_item.get('from') or '').strip().lstrip('@').lower()
                    if sender:
                        seen_u.add('@' + sender)
                for mb in (c_item.get('members') or []):
                    mu = str(mb or '').strip().lower()
                    if mu.startswith('@') and mu not in seen_u:
                        seen_u.add(mu)
            for u_rec in db.registered_users().values():
                un_l = (u_rec.get('username') or '').lower()
                if un_l in seen_u and un_l != me.lower():
                    ust = db.load_user_state(u_rec['id'], merge_defaults, DEFAULT_STATE)
                    uu = ust.get('user', {})
                    uset = ust.get('settings', {})
                    profiles_map[un_l] = {
                        'username': u_rec['username'],
                        'name': uu.get('name') or u_rec['name'],
                        'avatar_image': uu.get('avatar_image', ''),
                        'avatar_emoji': uu.get('avatar_emoji', ''),
                        'premium_months': uu.get('premium_months', 0),
                        'premium_emoji': uu.get('premium_emoji', ''),
                        'premium_gift': uu.get('premium_gift'),
                        'show_premium_badge': uset.get('show_premium_badge', True),
                        'is_creator': bool(uu.get('is_creator')) or un_l in CREATOR_USERNAMES,
                    }
            return self.send_json(200, {
                'ok': True,
                'me': me,
                'me_profile': me_profile,
                'profiles': profiles_map,
                'accounts': state.get('accounts', []),
                'chats': visible_chats,
            })

        m_em = re.match(r'^/api/apple-emoji/([0-9a-f-]+)\.png$', path)
        if m_em:
            code = m_em.group(1)
            em_dir = ROOT / 'data' / 'emojis'
            em_dir.mkdir(parents=True, exist_ok=True)
            cache_file = em_dir / f'{code}.png'
            if not cache_file.exists():
                candidates = [code]
                if '-fe0f' in code:
                    candidates.append(code.replace('-fe0f', ''))
                elif '-' not in code:
                    candidates.append(f'{code}-fe0f')
                data = None
                for cand in candidates:
                    try:
                        url = f'https://cdn.jsdelivr.net/npm/emoji-datasource-apple@15.1.2/img/apple/64/{cand}.png'
                        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(req, timeout=5) as resp:
                            data = resp.read()
                            if data:
                                break
                    except Exception:
                        pass
                if data:
                    cache_file.write_bytes(data)
            if cache_file.exists():
                body = cache_file.read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.send_header('Cache-Control', 'public, max-age=31536000')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(404)
            self.end_headers()
            return

        path = path.rstrip('/') or '/'
        if re.match(r'^/(?:u|user)/@?[a-zA-Z0-9_]{1,32}$', path):
            target = ROOT / 'my-assets.html'
            if target.exists():
                return self.send_html(200, target.read_text(encoding='utf-8'))

        if path in ROUTE_MAP:
            target = ROOT / ROUTE_MAP[path]
            if target.exists():
                source = target.read_text(encoding='utf-8')
                return self.send_html(200, render_gift_directory(source) if target.name == 'gifts.html' else source)

        m_gift_col = re.match(r'^/gifts/([a-zA-Z0-9_-]+)/?$', path)
        if m_gift_col:
            slug = m_gift_col.group(1).lower()
            if slug in list_gift_slugs() or any(lot['slug'] == slug for lot in catalog_lots('gift').values()):
                return self.send_html(200, render_gift_collection(slug))

        lot = self.find_lot(path, load_state()) if path.startswith(('/username/', '/number/', '/gift/')) else None
        if lot:
            return self.send_html(200, render_lot_page(lot, path))

        return super().do_GET()

    def send_head(self):
        relative = pathlib.Path(self.translate_path(self.path)).relative_to(ROOT)
        if relative.parts and (relative.parts[0] in ('css', 'js', 'img', 'fonts', 'file')
                               or relative.as_posix() in ROUTE_MAP.values()):
            if (ROOT / relative).is_file():
                return super().send_head()
        self.send_error(404)
        return None

    def find_lot(self, path, state):
        match = match_lot_path(path)
        if match:
            kind, slug = (part for part in match.groups() if part is not None)
            return resolve_lot(kind, slug.lstrip('@'), state)
        return None

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip('/')
        if path == '/api/music/upload':
            return self.receive_music(parsed.query)
        if path == '/api/music/cover':
            return self.receive_music_cover(parsed.query)
        try:
            payload = self.read_json_body()
            if not isinstance(payload, dict):
                raise ValueError('Expected JSON object')
        except (ValueError, UnicodeError):
            return self.send_json(400, {'ok': False, 'error': 'Invalid JSON'})

        if path == '/api/auth/register':
            source = self.signup_source()
            retry = signup_captcha.limit('attempt', source, 15, 300)
            if retry:
                return self.retry_later(retry, 'Слишком много попыток регистрации. Подождите несколько минут.')
            if not self.auth_captcha_ok(payload):
                return self.send_json(400, {'ok': False, 'error': 'Код неверный или устарел. Введите новый код.'})
            browser = self.signup_browser()
            raw_u = str(payload.get('username') or '').strip()
            uname = '@' + raw_u.lstrip('@')
            name = str(payload.get('name') or uname.lstrip('@')).strip() or uname.lstrip('@')
            pw = str(payload.get('password') or '')
            phone = db.normalize_phone(payload.get('phone'))
            if not phone or not phone.startswith('+7'):
                return self.send_json(400, {'ok': False, 'error': 'Введите номер +7 и 10 цифр'})
            if not re.fullmatch(r'@[a-zA-Z0-9_]{2,32}', uname):
                return self.send_json(400, {'ok': False, 'error': 'Юзернейм: 2-32 символа (a-z, 0-9, _)'})
            if len(pw) < 4:
                return self.send_json(400, {'ok': False, 'error': 'Пароль минимум 4 символа'})
            with STATE_LOCK:
                g_state = db.load_state(merge_defaults, DEFAULT_STATE)
                if is_username_taken(g_state, uname, allow_owned=False):
                    return self.send_json(400, {'ok': False, 'error': f'Юзернейм {uname} уже занят'})
                init_st = copy.deepcopy(DEFAULT_STATE)
                init_st['user']['username'] = uname
                init_st['user']['name'] = name
                init_st['user']['ton_balance'] = 1.0
                init_st['user']['wallet'] = full_wallet_addr(uname or phone or uuid.uuid4().hex)
                init_st['accounts'] = [{'username': uname, 'name': name, 'avatar': name[:2].upper(), 'status': 'online'}]
                init_st['history'] = [{'time': msk_now().strftime('%Y-%m-%d %H:%M'), 'action': 'Welcome Bonus', 'amount': '+1 TON'}]
                init_st = merge_defaults(init_st)
                account = db.create_user(uname, name, pw, init_st, phone)
                if not account:
                    return self.send_json(409, {'ok': False, 'error': 'Этот номер уже привязан к аккаунту'})
                user_obj, token = account
                return self.send_json(200, {'ok': True, 'user': user_obj, 'state': state_response(init_st, user_obj)}, [
                    ('Set-Cookie', f'frag_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000')
                ])

        if path in ('/api/auth/login', '/api/auth/migrate-phone'):
            source = self.signup_source()
            retry = signup_captcha.limit('login-attempt', source, 30, 300)
            if retry:
                return self.retry_later(retry, 'Слишком много попыток входа. Попробуйте позже.')
            migrating = path == '/api/auth/migrate-phone'
            phone = db.normalize_phone(payload.get('phone'))
            if not phone or (migrating and not phone.startswith('+7')):
                hint = 'Введите номер +7 и 10 цифр' if migrating else 'Введите номер в формате +7 или +888'
                return self.send_json(400, {'ok': False, 'error': hint})
            username = '@' + str(payload.get('username') or '').strip().lstrip('@') if migrating else None
            if migrating and not re.fullmatch(r'@[a-zA-Z0-9_]{2,32}', username):
                return self.send_json(400, {'ok': False, 'error': 'Введите прежний юзернейм'})
            identity = hashlib.sha256((username.lower() if username else phone).encode('utf-8')).digest()
            captcha_required = (
                signup_captcha.limit('login-account-failed', identity, 4, 600, record=False)
                or signup_captcha.limit('login-source-failed', source, 6, 600, record=False)
            )
            if captcha_required and not self.auth_captcha_ok(payload):
                return self.send_json(403, {
                    'ok': False, 'captcha_required': True, 'error': 'Введите новый код с картинки, чтобы продолжить вход.'
                })
            pw = str(payload.get('password') or '')
            auth_res = db.authenticate_user(phone, pw, legacy_username=username)
            if not auth_res:
                signup_captcha.limit('login-account-failed', identity, 4, 600)
                signup_captcha.limit('login-source-failed', source, 6, 600)
                hint = ('Проверьте юзернейм и пароль. Привязка доступна для старого аккаунта со свободным номером +7.'
                        if migrating else 'Неверный номер или пароль')
                return self.send_json(401, {'ok': False, 'error': hint, 'captcha_required': bool(captcha_required)})
            user_obj, token = auth_res
            signup_captcha.reset_limit('login-account-failed', identity)
            st = db.load_user_state(user_obj['id'], merge_defaults, DEFAULT_STATE)
            if st.get('user', {}).get('banned'):
                db.delete_session(token)
                return self.send_json(403, {'ok': False, 'error': 'Аккаунт заблокирован администратором'})
            return self.send_json(200, {'ok': True, 'user': user_obj, 'state': state_response(st, user_obj)}, [
                ('Set-Cookie', f'frag_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000')
            ])

        if path == '/api/auth/logout':
            tok = self.get_session_token()
            db.delete_session(tok)
            return self.send_json(200, {'ok': True}, [
                ('Set-Cookie', 'frag_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0')
            ])

        auth_user = self.get_auth_user()
        if not auth_user:
            return self.send_json(401, {'ok': False, 'error': 'Сначала войдите или зарегистрируйтесь'})
        REQUEST_CTX.user_id = auth_user['id']
        try:
            with STATE_LOCK:
                state = load_state()
                if state['user'].get('banned'):
                    return self.send_json(403, {'ok': False, 'error': 'Ваш аккаунт заблокирован администратором'})
                try:
                    return self.apply_post(path, payload, state)
                except (ValueError, TypeError, AttributeError, OverflowError) as exc:
                    import traceback
                    traceback.print_exc()
                    return self.send_json(400, {'ok': False, 'error': f'Проверьте введённые данные ({type(exc).__name__}: {exc})'})
        finally:
            REQUEST_CTX.user_id = None

    def apply_post(self, path, payload, state):
        uid = REQUEST_CTX.user_id
        auth_user = {"id": uid, "username": state["user"]["username"], "name": state["user"]["name"]}
        timestamp = msk_now()
        now = timestamp.strftime('%Y-%m-%d %H:%M')
        hhmm = timestamp.strftime('%H:%M')

        if path == '/api/settings/phone':
            phone = db.normalize_phone(payload.get('phone'))
            settings = db.phone_settings(uid)
            if not settings:
                if not phone or not phone.startswith('+7'):
                    return self.send_json(400, {'ok': False, 'error': 'Введите номер +7 и 10 цифр'})
                if not db.bind_base_phone(uid, phone):
                    return self.send_json(409, {'ok': False, 'error': 'Этот номер уже привязан к аккаунту'})
            else:
                if phone != settings['base'] and phone not in db.owned_phone_numbers(state):
                    return self.send_json(400, {'ok': False, 'error': 'Выберите свой базовый или анонимный номер'})
                if not db.select_login_phone(uid, None if phone == settings['base'] else phone):
                    return self.send_json(409, {'ok': False, 'error': 'Этот анонимный номер уже используется'})
            return self.send_json(200, {'ok': True, 'phone': db.phone_settings(uid)})

        if path == '/api/gifts/regular/buy':
            slug = payload.get('slug')
            operation = payload.get('id')
            if not isinstance(operation, str) or not re.fullmatch(r'[0-9a-f]{32}', operation):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный номер покупки'})
            previous = next((entry for entry in state['history'] if entry.get('regular_purchase_id') == operation), None)
            if previous:
                if previous.get('regular_purchase_slug') != slug:
                    return self.send_json(409, {'ok': False, 'error': 'Выберите подарок заново'})
                return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})
            quote = regular_gift_quote(slug)
            if not quote:
                return self.send_json(404, {'ok': False, 'error': 'Подарок не найден'})
            cost = quote['buy_stars']
            if payload.get('stars') != cost:
                return self.send_json(409, {'ok': False, 'error': 'Цена обновилась. Откройте каталог заново.'})
            if state['user']['stars_balance'] < cost:
                return self.send_json(400, {'ok': False, 'error': 'Не хватает Stars для покупки'})
            state['user']['stars_balance'] -= cost
            state['regular_gifts'].insert(0, {'id': operation, 'slug': slug, 'acquired_at': now})
            state['history'].insert(0, {
                'time': now, 'action': f'Куплен подарок {quote["title"]}', 'amount': f'-{cost} Stars',
                'regular_purchase_id': operation, 'regular_purchase_slug': slug,
            })
            save_state(state)
            return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})

        if path == '/api/gifts/regular/upgrade':
            gift_id = payload.get('id')
            regular = next((gift for gift in state['regular_gifts'] if gift['id'] == gift_id), None)
            if regular is None:
                existing = next((gift for gift in state['owned_gifts'] if gift.get('regular_gift_id') == gift_id), None) if gift_id else None
                if existing:
                    return self.send_json(200, {'ok': True, 'gift': existing, 'state': state_response(state, auth_user)})
                return self.send_json(404, {'ok': False, 'error': 'Обычный подарок не найден'})
            slug = regular['slug']
            quote = regular_gift_quote(slug)
            if not quote:
                return self.send_json(404, {'ok': False, 'error': 'Улучшение этой коллекции недоступно'})
            cost = quote['upgrade_stars']
            if payload.get('stars') != cost:
                return self.send_json(409, {'ok': False, 'error': 'Цена улучшения обновилась. Обновите профиль.'})
            if state['user']['stars_balance'] < cost:
                return self.send_json(400, {'ok': False, 'error': 'Не хватает Stars для улучшения'})
            taken, _, _ = get_taken_sets(state)
            issued = db.all_issued_identifiers()['gift']
            while True:
                title = f'{slug_to_title(slug)} #{random.randint(10000, 999999)}'
                if title.lower() not in taken and item_key('gift', title) not in issued:
                    break
            model_key = random.choice(tuple(GIFT_UPGRADE_MODELS))
            backdrop = random.choice(GIFT_BACKDROPS)
            symbol, symbol_icon = random.choice(GIFT_UPGRADE_SYMBOLS)
            gift = {
                'slug': slug, 'title': title, 'model': GIFT_UPGRADE_MODELS[model_key], 'model_key': model_key,
                'backdrop': backdrop, 'backdrop_bg': BACKDROP_STYLES[backdrop], 'symbol': symbol,
                'symbol_icon': symbol_icon, 'thumb': quote['thumb'], 'regular_gift_id': gift_id,
                'acquired_at': now, 'source': 'Улучшение подарка',
            }
            state['user']['stars_balance'] -= cost
            state['regular_gifts'].remove(regular)
            state['owned_gifts'].insert(0, gift)
            state['history'].insert(0, {'time': now, 'action': f'Улучшен подарок {title}', 'amount': f'-{cost} Stars'})
            save_state(state)
            return self.send_json(200, {'ok': True, 'gift': gift, 'state': state_response(state, auth_user)})

        if path == '/api/buy':
            item_type = payload.get('type')
            if item_type == 'stars':
                stars_qty = int(str(payload.get('stars', 0)))
                if not 50 <= stars_qty <= 1_000_000:
                    return self.send_json(400, {'ok': False, 'error': 'Укажите от 50 до 1 000 000 Stars'})
                price = (stars_qty * 3 + 1) // 2 / 100
                label = f'{stars_qty} Telegram Stars'
            elif item_type == 'premium':
                months = int(str(payload.get('months', 0)))
                price = {3: 16, 6: 22, 12: 38}.get(months)
                if price is None:
                    return self.send_json(400, {'ok': False, 'error': 'Выберите 3, 6 или 12 месяцев'})
                label = f'Telegram Premium ({months} мес.)'
            else:
                lot = self.find_lot(payload.get('lot', ''), state)
                if not lot:
                    return self.send_json(404, {'ok': False, 'error': 'Лот не найден'})
                if lot.get('owned') or lot.get('sold') or lot.get('listed'):
                    return self.send_json(400, {'ok': False, 'error': 'Лот недоступен для покупки'})
                item_type, price, label = lot['type'], lot['price'], lot['title']
            if parse_amount(payload.get('price')) != price:
                return self.send_json(409, {'ok': False, 'error': 'Цена изменилась. Обновите страницу'})

            if state['user']['ton_balance'] < price:
                return self.send_json(400, {'ok': False, 'error': 'Недостаточно TON на балансе'})

            state['user']['ton_balance'] = round(state['user']['ton_balance'] - price, 4)

            if item_type == 'username':
                uname = label if label.startswith('@') else '@' + label
                state['owned_usernames'].insert(0, {
                    'name': uname, 'address': uname.lstrip('@') + '.t.me',
                    'price': price, 'acquired_at': now, 'source': 'Purchased',
                })
            elif item_type == 'number':
                state['owned_numbers'].insert(0, {
                    'number': label, 'price': price,
                    'acquired_at': now, 'source': 'Purchased',
                })
            elif item_type == 'gift':
                backdrop = lot['backdrop']
                state['owned_gifts'].insert(0, {
                    'slug': lot['slug'], 'title': label,
                    'model': lot['model'],
                    'backdrop': backdrop,
                    'backdrop_bg': BACKDROP_STYLES.get(backdrop, ''),
                    'price': price, 'thumb': lot['thumb'],
                    'acquired_at': now, 'source': 'Purchased',
                })
            elif item_type == 'stars':
                state['user']['stars_balance'] += stars_qty
            elif item_type == 'premium':
                state['user']['premium_months'] = int(state['user'].get('premium_months', 0) or 0) + months
                state['settings']['show_premium_badge'] = True

            state['history'].insert(0, {'time': now, 'action': f'Purchased {label}', 'amount': f'-{price:g} TON'})
            save_state(state)
            return self.send_json(200, {'ok': True, 'state': state})

        if path == '/api/list_item':
            bucket = payload.get('bucket')
            idx = int(payload.get('index', -1))
            ask_price = parse_amount(payload.get('price', 0) or 0)
            if bucket not in ('owned_usernames', 'owned_numbers', 'owned_gifts') or idx < 0 or idx >= len(state[bucket]):
                return self.send_json(400, {'ok': False, 'error': 'Предмет не найден'})
            if ask_price <= 0:
                return self.send_json(400, {'ok': False, 'error': 'Укажите цену > 0'})

            currency = 'stars' if str(payload.get('currency') or '').lower() == 'stars' else 'ton'
            if currency == 'stars':
                ask_price = max(1, int(round(ask_price)))
            item = state[bucket].pop(idx)
            kind = 'username' if bucket == 'owned_usernames' else ('number' if bucket == 'owned_numbers' else 'gift')
            title = item.get('name') or item.get('number') or item.get('title')
            cur_lbl = '★' if currency == 'stars' else 'TON'
            state['listings'].insert(0, {
                'id': f'{kind}-{uuid.uuid4().hex}',
                'kind': kind,
                'title': title,
                'price': ask_price,
                'currency': currency,
                'item': item,
                'listed_at': now,
                'seller': state['user']['username'],
                'seller_id': auth_user['id'],
            })
            state['history'].insert(0, {'time': now, 'action': f'Listed {title} for {ask_price:g} {cur_lbl}', 'amount': 'On Sale'})
            save_state(state)
            return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})

        if path == '/api/delist_item':
            lid = payload.get('id')
            for i, lst in enumerate(state['listings']):
                if lst.get('id') == lid:
                    removed = state['listings'].pop(i)
                    kind = removed['kind']
                    bucket = 'owned_usernames' if kind == 'username' else ('owned_numbers' if kind == 'number' else 'owned_gifts')
                    state[bucket].insert(0, removed['item'])
                    state['history'].insert(0, {'time': now, 'action': f'Delisted {removed["title"]}', 'amount': '—'})
                    save_state(state)
                    return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})
            return self.send_json(404, {'ok': False, 'error': 'Listing not found'})

        if path == '/api/music':
            action = payload.get('action')
            removed_media = []
            if action == 'select':
                state['user']['active_track'] = int(payload.get('index', 0))
            elif action == 'add':
                title = (payload.get('title') or '').strip()
                artist = (payload.get('artist') or 'Unknown').strip()
                url = (payload.get('url') or 'synth:midnight').strip()
                if title:
                    state['user']['tracks'].append({'id': uuid.uuid4().hex, 'title': title, 'artist': artist, 'url': url, 'duration': '3:00'})
                    state['user']['active_track'] = len(state['user']['tracks']) - 1
            elif action == 'delete':
                idx = int(payload.get('index', -1))
                if 0 <= idx < len(state['user']['tracks']):
                    track = state['user']['tracks'].pop(idx)
                    removed_media = [(track[key], None, None) for key in ('upload_id', 'cover_id') if track.get(key)]
                    state['user']['active_track'] = 0
            if removed_media:
                db.save_user_state(uid, state, music=removed_media)
            else:
                save_state(state)
            return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})

        if path == '/api/messenger':
            action = payload.get('action', 'send')
            me = (payload.get('me') or state['user']['username']).strip()
            if not me.startswith('@'):
                me = '@' + me

            if not re.fullmatch(r'@[a-zA-Z0-9_]{1,32}', me):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный @username'})

            if action == 'register':
                name = (payload.get('name') or me.lstrip('@')).strip()
                existing = next((a for a in state['accounts'] if a['username'].lower() == me.lower()), None)
                if not payload.get('login') and (existing or is_username_taken(state, me, allow_owned=False)):
                    return self.send_json(400, {'ok': False, 'error': f'Юзернейм {me} уже занят!'})
                if not existing and payload.get('login'):
                    return self.send_json(404, {'ok': False, 'error': 'Аккаунт не найден'})
                if not existing:
                    state['accounts'].append({'username': me, 'name': name, 'avatar': name[:2].upper(), 'status': 'online'})
                save_state(state)
                return self.send_json(200, {'ok': True, 'me': me, 'accounts': state['accounts']})

            if action == 'open_dm':
                target = (payload.get('target') or '').strip()
                if target.lower().lstrip('@') in ('chat', 'fragment_community'):
                    ensure_community_chat()
                    return self.send_json(200, {'ok': True, 'chat_id': COMMUNITY_CHAT_ID})
                if not target:
                    return self.send_json(400, {'ok': False, 'error': 'Укажите @username'})
                if not target.startswith('@'):
                    target = '@' + target
                if not re.fullmatch(r'@[a-zA-Z0-9_]{1,32}', target):
                    return self.send_json(400, {'ok': False, 'error': 'Некорректный @username'})
                bot_chat = next((c for c in state.get('chats', []) if c.get('username', '').lower() == target.lower()), None)
                if bot_chat:
                    return self.send_json(200, {'ok': True, 'chat_id': bot_chat['id']})
                recipient = registered_user(target)
                if not recipient:
                    return self.send_json(404, {'ok': False, 'error': f'Пользователь {target} не найден'})
                if recipient['id'] == auth_user['id']:
                    return self.send_json(400, {'ok': False, 'error': 'Нельзя открыть личный чат с самим собой'})
                chat = direct_chat(state, recipient)
                db.save_shared_chat(chat)
                return self.send_json(200, {'ok': True, 'chat_id': chat['id']})

            if action == 'create_group':
                title = (payload.get('title') or '').strip()
                if not title:
                    return self.send_json(400, {'ok': False, 'error': 'Укажите название группы'})
                cid = 'grp_' + uuid.uuid4().hex
                state['chats'].insert(0, {
                    'id': cid, 'type': 'group', 'title': title,
                    'members': [me], 'avatar': title[:2].upper(),
                    'status': 'group', 'messages': []
                })
                save_state(state)
                return self.send_json(200, {'ok': True, 'chat_id': cid})

            if action == 'typing':
                chat_id = payload.get('chat_id')
                if chat_id:
                    TYPING_STATUS.setdefault(chat_id, {})[auth_user['id']] = {
                        'username': state['user']['username'],
                        'ts': time.time(),
                    }
                return self.send_json(200, {'ok': True})

            if action == 'send':
                if payload.get('chat_id'):
                    TYPING_STATUS.get(payload.get('chat_id'), {}).pop(auth_user['id'], None)
                chat_id = payload.get('chat_id')
                text = (payload.get('text') or '').strip()
                img = payload.get('image')
                if isinstance(img, str) and img.startswith('data:image/') and len(img) <= 450000:
                    pass
                else:
                    img = None
                sticker = payload.get('sticker')
                if not (isinstance(sticker, str) and (sticker.startswith('/file/gifts/') or sticker.startswith('/file/stickers/'))):
                    sticker = None
                gif = payload.get('gif')
                if not (isinstance(gif, str) and (gif.startswith('data:image/') or gif.startswith('/')) and len(gif) <= 900000):
                    gif = None
                voice = payload.get('voice')
                if not (isinstance(voice, str) and voice.startswith('data:audio/') and len(voice) <= 1800000):
                    voice = None
                circle = payload.get('circle')
                if not (isinstance(circle, str) and circle.startswith('data:video/') and len(circle) <= 2600000):
                    circle = None
                duration = str(payload.get('duration') or '')[:12] if (voice or circle) else ''
                if not text and not img and not sticker and not gif and not voice and not circle:
                    return self.send_json(400, {'ok': False, 'error': 'Empty'})
                if not text:
                    text = 'Стикер' if sticker else ('GIF' if gif else ('Голосовое сообщение' if voice else ('Видеосообщение' if circle else 'Фото')))
                shared = db.get_shared_chat(chat_id)
                plain_text = text if not (img or sticker or gif or voice or circle) else ''
                if shared and auth_user['id'] in shared.get('member_ids', []):
                    if state['user']['username'].lower() in [m.lower() for m in shared.get('muted', [])]:
                        return self.send_json(403, {'ok': False, 'error': 'Вы заглушены в этом чате'})
                    wait = self.chat_send_wait(auth_user['id'], chat_id, plain_text)
                    if wait:
                        return self.retry_later(*wait)
                    msg = {
                        'id': 'm_' + uuid.uuid4().hex,
                        'from_user_id': auth_user['id'],
                        'from': state['user']['username'],
                        'from_name': state['user']['name'],
                        'text': text,
                        'time': hhmm,
                    }
                    if img:
                        msg['image'] = img
                    if sticker:
                        msg['sticker'] = sticker
                    if gif:
                        msg['gif'] = gif
                    if voice:
                        msg['voice'] = voice
                        if duration: msg['duration'] = duration
                    if circle:
                        msg['circle'] = circle
                        if duration: msg['duration'] = duration
                    if payload.get('reply_to'):
                        msg['reply_to'] = payload['reply_to']
                    if payload.get('card'):
                        msg['card'] = payload['card']
                    shared.setdefault('messages', []).append(msg)
                    db.save_shared_chat(shared)
                    return self.send_json(200, {'ok': True, 'message': msg})
                acc = next((a for a in state['accounts'] if a['username'].lower() == me.lower()), None)
                from_name = acc['name'] if acc else me.lstrip('@')
                for c in state['chats']:
                    members = [m.lower() for m in c.get('members', [])]
                    if c['id'] == chat_id and (not members or me.lower() in members or chat_id == 'general'):
                        wait = self.chat_send_wait(auth_user['id'], chat_id, plain_text)
                        if wait:
                            return self.retry_later(*wait)
                        msg = {
                            'id': 'm_' + uuid.uuid4().hex,
                            'from': me,
                            'from_name': from_name,
                            'text': text,
                            'time': hhmm,
                        }
                        if payload.get('reply_to'):
                            msg['reply_to'] = payload['reply_to']
                        if img:
                            msg['image'] = img
                        if sticker:
                            msg['sticker'] = sticker
                        if gif:
                            msg['gif'] = gif
                        if voice:
                            msg['voice'] = voice
                            if duration: msg['duration'] = duration
                        if circle:
                            msg['circle'] = circle
                            if duration: msg['duration'] = duration
                        if payload.get('card'):
                            msg['card'] = payload['card']
                        c['messages'].append(msg)
                        save_state(state)
                        return self.send_json(200, {'ok': True, 'message': msg})
                return self.send_json(404, {'ok': False, 'error': 'Chat not found'})

            if action == 'send_gift':
                chat_id = payload.get('chat_id')
                gift_idx = payload.get('gift_idx')
                bucket = payload.get('bucket') or 'owned_gifts'
                comment = (payload.get('comment') or '').strip()[:120]
                shared = db.get_shared_chat(chat_id)
                if not shared or auth_user['id'] not in shared.get('member_ids', []) or shared.get('type') != 'dm':
                    return self.send_json(400, {'ok': False, 'error': 'Подарки можно отправлять только в личном чате'})
                others = [uid for uid in shared.get('member_ids', []) if uid != auth_user['id']]
                if not others:
                    return self.send_json(400, {'ok': False, 'error': 'Получатель не найден'})
                rec_id = others[0]
                rec_state = db.load_user_state(rec_id, merge_defaults, DEFAULT_STATE)
                if not rec_state:
                    return self.send_json(404, {'ok': False, 'error': 'Профиль получателя не найден'})
                try:
                    g_idx = int(gift_idx)
                except (TypeError, ValueError):
                    return self.send_json(400, {'ok': False, 'error': 'Выберите подарок'})
                if bucket == 'regular_gifts':
                    reg_list = state.get('regular_gifts', [])
                    if g_idx < 0 or g_idx >= len(reg_list):
                        return self.send_json(400, {'ok': False, 'error': 'Подарок не найден в инвентаре'})
                    reg = dict(reg_list.pop(g_idx))
                    reg['from_username'] = state['user']['username']
                    rec_state.setdefault('regular_gifts', []).insert(0, reg)
                    quote = regular_gift_quote(reg.get('slug')) or {}
                    gift_card = {
                        'title': quote.get('title') or reg.get('slug') or 'Gift',
                        'thumb': quote.get('thumb') or '/img/fragment_icon.svg',
                        'model': 'Обычный подарок',
                        'backdrop': '',
                        'backdrop_bg': 'radial-gradient(circle,#263b54,#111a26)',
                        'collection_floor': None,
                        'comment': comment,
                        'to_username': rec_state['user']['username'],
                    }
                else:
                    owned_gifts = state.get('owned_gifts', [])
                    if g_idx < 0 or g_idx >= len(owned_gifts):
                        return self.send_json(400, {'ok': False, 'error': 'Подарок не найден в инвентаре'})
                    gift = dict(owned_gifts.pop(g_idx))
                    gift['pinned'] = False
                    gift['source'] = f"Подарок от {state['user']['username']}"
                    rec_state.setdefault('owned_gifts', []).insert(0, gift)
                    gift_card = {
                        'title': gift.get('title', 'NFT Gift'),
                        'thumb': gift.get('thumb', '/img/fragment_icon.svg'),
                        'model': gift.get('model', ''),
                        'backdrop': gift.get('backdrop', ''),
                        'backdrop_bg': gift.get('backdrop_bg', ''),
                        'collection_floor': gift.get('collection_floor'),
                        'comment': comment,
                        'to_username': rec_state['user']['username'],
                    }
                msg = {
                    'id': 'm_' + uuid.uuid4().hex,
                    'from_user_id': auth_user['id'],
                    'from': state['user']['username'],
                    'from_name': state['user']['name'],
                    'type': 'gift_card',
                    'text': f"🎁 Подарок: {gift_card['title']}",
                    'gift': gift_card,
                    'time': hhmm,
                }
                shared.setdefault('messages', []).append(msg)
                save_accounts({auth_user['id']: state, rec_id: rec_state}, chat=shared)
                return self.send_json(200, {'ok': True, 'message': msg, 'owned_gifts': state.get('owned_gifts', [])})

            if action == 'send_asset':
                chat_id = payload.get('chat_id')
                kind = payload.get('kind')
                try:
                    a_idx = int(payload.get('idx'))
                except (TypeError, ValueError):
                    return self.send_json(400, {'ok': False, 'error': 'Некорректный актив'})
                asset_obj = None
                if kind == 'gift':
                    lst = state.get('owned_gifts', [])
                    if 0 <= a_idx < len(lst):
                        g = lst[a_idx]
                        asset_obj = {
                            'kind': 'gift',
                            'title': g.get('title', 'NFT Gift'),
                            'subtitle': ' · '.join([x for x in (g.get('model'), g.get('backdrop')) if x]) or 'NFT Gift',
                            'thumb': g.get('thumb', '/img/fragment_icon.svg'),
                            'backdrop_bg': g.get('backdrop_bg', 'radial-gradient(circle,#26364a,#101722)'),
                            'price': g.get('collection_floor'),
                            'owner': state['user']['username'],
                        }
                elif kind == 'number':
                    lst = state.get('owned_numbers', [])
                    if 0 <= a_idx < len(lst):
                        n = lst[a_idx]
                        asset_obj = {
                            'kind': 'number',
                            'title': n.get('number', '+888'),
                            'subtitle': f"Анонимный номер · {n.get('source', 'Fragment')}",
                            'thumb': '',
                            'backdrop_bg': 'linear-gradient(135deg,#183654,#0d1b2a)',
                            'price': n.get('price'),
                            'owner': state['user']['username'],
                        }
                elif kind == 'username':
                    lst = state.get('owned_usernames', [])
                    if 0 <= a_idx < len(lst):
                        u_item = lst[a_idx]
                        asset_obj = {
                            'kind': 'username',
                            'title': u_item.get('name', '@username'),
                            'subtitle': u_item.get('address') or 'Коллекционный юзернейм',
                            'thumb': '',
                            'backdrop_bg': 'linear-gradient(135deg,#1b3556,#121d2e)',
                            'price': u_item.get('price'),
                            'owner': state['user']['username'],
                        }
                if not asset_obj:
                    return self.send_json(404, {'ok': False, 'error': 'Актив не найден'})
                msg = {
                    'id': 'm_' + uuid.uuid4().hex,
                    'from_user_id': auth_user['id'],
                    'from': state['user']['username'],
                    'from_name': state['user']['name'],
                    'type': 'asset_card',
                    'text': f"💎 Актив: {asset_obj['title']}",
                    'asset': asset_obj,
                    'time': hhmm,
                }
                shared = db.get_shared_chat(chat_id)
                if shared and auth_user['id'] in shared.get('member_ids', []):
                    shared.setdefault('messages', []).append(msg)
                    db.save_shared_chat(shared)
                    return self.send_json(200, {'ok': True, 'message': msg})
                for c in state['chats']:
                    if c['id'] == chat_id:
                        c['messages'].append(msg)
                        save_state(state)
                        return self.send_json(200, {'ok': True, 'message': msg})
                return self.send_json(404, {'ok': False, 'error': 'Chat not found'})

            if action == 'mute_user':
                if state['user']['username'].lower() not in CREATOR_USERNAMES:
                    return self.send_json(403, {'ok': False, 'error': 'Только админы чата могут мутить'})
                chat_id = payload.get('chat_id') or COMMUNITY_CHAT_ID
                target_u = '@' + str(payload.get('username') or '').strip().lstrip('@').lower()
                if target_u in CREATOR_USERNAMES:
                    return self.send_json(400, {'ok': False, 'error': 'Нельзя замутить администратора'})
                shared = db.get_shared_chat(chat_id)
                if not shared:
                    return self.send_json(404, {'ok': False, 'error': 'Чат не найден'})
                muted_list = [m.lower() for m in shared.get('muted', [])]
                if target_u in muted_list:
                    muted_list = [m for m in muted_list if m != target_u]
                    is_muted = False
                else:
                    muted_list.append(target_u)
                    is_muted = True
                shared['muted'] = muted_list
                db.save_shared_chat(shared)
                return self.send_json(200, {'ok': True, 'muted': is_muted})

            if action == 'clear_chat':
                chat_id = payload.get('chat_id')
                shared = db.get_shared_chat(chat_id)
                if shared and auth_user['id'] in shared.get('member_ids', []):
                    shared['messages'] = []
                    shared['pinned'] = None
                    db.save_shared_chat(shared)
                    return self.send_json(200, {'ok': True})
                chat = next((c for c in state['chats'] if c['id'] == chat_id), None)
                if chat:
                    chat['messages'] = []
                    chat['pinned'] = None
                    save_state(state)
                return self.send_json(200, {'ok': True})

            if action == 'pin_msg':
                chat_id = payload.get('chat_id')
                shared = db.get_shared_chat(chat_id)
                if shared and auth_user['id'] in shared.get('member_ids', []):
                    shared['pinned'] = payload.get('text') or ''
                    db.save_shared_chat(shared)
                    return self.send_json(200, {'ok': True})
                chat = next((c for c in state['chats'] if c['id'] == chat_id), None)
                if chat:
                    chat['pinned'] = payload.get('text') or ''
                    save_state(state)
                return self.send_json(200, {'ok': True})

            if action == 'react':
                chat_id = payload.get('chat_id')
                shared = db.get_shared_chat(chat_id)
                chat = shared if (shared and auth_user['id'] in shared.get('member_ids', [])) else next(
                    (c for c in state['chats'] if c['id'] == chat_id), None
                )
                message = next((m for m in chat['messages'] if m.get('id') == payload.get('msg_id')), None) if chat else None
                emoji = (payload.get('emoji') or '??').strip()
                if not message:
                    return self.send_json(404, {'ok': False, 'error': 'Сообщение не найдено'})
                rx = message.setdefault('reactions', {})
                users = rx.setdefault(emoji, [])
                if me.lower() in [u.lower() for u in users]:
                    rx[emoji] = [u for u in users if u.lower() != me.lower()]
                    if not rx[emoji]:
                        del rx[emoji]
                else:
                    users.append(me)
                if chat is shared:
                    db.save_shared_chat(shared)
                else:
                    save_state(state)
                return self.send_json(200, {'ok': True})

            if action in ('edit_msg', 'delete_msg'):
                chat_id = payload.get('chat_id')
                shared = db.get_shared_chat(chat_id)
                chat = shared if (shared and auth_user['id'] in shared.get('member_ids', [])) else next(
                    (c for c in state['chats'] if c['id'] == chat_id), None
                )
                message = next((m for m in chat['messages'] if m.get('id') == payload.get('msg_id')
                                and (m.get('from_user_id') == auth_user['id'] or m.get('from', '').lower() == me.lower())), None) if chat else None
                if not message:
                    return self.send_json(404, {'ok': False, 'error': 'Сообщение не найдено'})
                if action == 'delete_msg':
                    chat['messages'].remove(message)
                else:
                    if message.get('type') in ('ton_transfer', 'gift_card', 'asset_card', 'bot_deal'):
                        return self.send_json(403, {'ok': False, 'error': 'Системные переводы и подарки нельзя редактировать'})
                    text = (payload.get('text') or '').strip()
                    if not text:
                        return self.send_json(400, {'ok': False, 'error': 'Введите сообщение'})
                    message.update(text=text, edited=True)
                if chat is shared:
                    db.save_shared_chat(shared)
                else:
                    save_state(state)
                return self.send_json(200, {'ok': True})

            return self.send_json(400, {'ok': False, 'error': 'Unknown messenger action'})

        if path == '/api/settings':
            for key in ('theme', 'accent'):
                if key in payload:
                    state['settings'][key] = str(payload[key])
            for bkey in ('show_floating_gifts', 'show_premium_badge', 'hide_gifts', 'hide_numbers', 'hide_usernames'):
                if bkey in payload:
                    state['settings'][bkey] = bool(payload[bkey])
            has_prem = int(state['user'].get('premium_months', 0) or 0) > 0
            max_bio = 140 if has_prem else 70
            if 'bio' in payload:
                bio_val = str(payload['bio']).strip()
                if len(bio_val) > max_bio:
                    msg = f'Описание максимум {max_bio} символов' + ('' if has_prem else ' (с Telegram Premium — до 140)')
                    return self.send_json(400, {'ok': False, 'error': msg})
                state['user']['bio'] = bio_val
            if 'avatar_image' in payload:
                av = str(payload['avatar_image'] or '').strip()
                if av and not re.match(r'^data:image/(png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/=]+$', av):
                    return self.send_json(400, {'ok': False, 'error': 'Некорректный формат изображения аватара'})
                if len(av) > 350000:
                    return self.send_json(400, {'ok': False, 'error': 'Аватар слишком большой'})
                state['user']['avatar_image'] = av
            if 'premium_emoji' in payload:
                state['user']['premium_emoji'] = str(payload['premium_emoji'] or '').strip()[:8] if has_prem else ''
            for ukey in ('name', 'wallet', 'status_text', 'avatar_emoji', 'profile_bg'):
                if ukey in payload:
                    state['user'][ukey] = str(payload[ukey]).strip()
            if 'username' in payload and str(payload['username']).strip():
                error = rename_profile(state, str(payload['username']).strip())
                if error:
                    return self.send_json(400, {'ok': False, 'error': error})
            save_state(state)
            return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})

        if path == '/api/profile/like':
            target_u = '@' + str(payload.get('username') or '').strip().lstrip('@')
            rec = registered_user(target_u)
            if not rec:
                return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})
            with STATE_LOCK:
                tst = db.load_user_state(rec['id'], merge_defaults, DEFAULT_STATE)
                likes = tst['user'].setdefault('profile_likes', [])
                me_id = auth_user['id']
                if me_id in likes:
                    likes.remove(me_id)
                    liked = False
                else:
                    likes.append(me_id)
                    liked = True
                db.save_user_state(rec['id'], tst)
            return self.send_json(200, {'ok': True, 'liked': liked, 'likes_count': len(likes)})

        if path == '/api/wear_gift':
            idx = payload.get('index')
            if idx is None or idx == '':
                state['user']['premium_gift'] = None
                save_state(state)
                return self.send_json(200, {'ok': True, 'wearing': False, 'state': state_response(state, auth_user)})
            gifts = state.get('owned_gifts', [])
            try:
                g_idx = int(idx)
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный подарок'})
            if g_idx < 0 or g_idx >= len(gifts):
                return self.send_json(404, {'ok': False, 'error': 'Подарок не найден'})
            g = gifts[g_idx]
            state['user']['premium_gift'] = {
                'title': g.get('title', 'NFT Gift'),
                'thumb': g.get('thumb', '/img/fragment_icon.svg'),
                'model': g.get('model', ''),
                'model_key': g.get('model_key', ''),
                'backdrop': g.get('backdrop', ''),
                'backdrop_bg': g.get('backdrop_bg', ''),
            }
            if g.get('backdrop_bg'):
                state['user']['profile_bg'] = g['backdrop_bg']
            save_state(state)
            return self.send_json(200, {'ok': True, 'wearing': True, 'state': state_response(state, auth_user)})

        if path == '/api/pin_asset':
            bucket = payload.get('bucket')
            if bucket not in ('owned_gifts', 'owned_numbers', 'owned_usernames'):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный тип'})
            try:
                idx = int(payload.get('index'))
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный индекс'})
            lst = state.get(bucket, [])
            if idx < 0 or idx >= len(lst):
                return self.send_json(404, {'ok': False, 'error': 'Предмет не найден'})
            item = lst[idx]
            new_pin = not bool(item.get('pinned'))
            item['pinned'] = new_pin
            if new_pin:
                lst.insert(0, lst.pop(idx))
            save_state(state)
            return self.send_json(200, {'ok': True, 'pinned': new_pin, 'state': state_response(state, auth_user)})

        if path == '/api/toggle_hide_item':
            bucket = payload.get('bucket')
            if bucket not in ('owned_gifts', 'owned_numbers', 'owned_usernames'):
                return self.send_json(400, {'ok': False, 'error': '???????????? ???'})
            try:
                idx = int(payload.get('index'))
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': '???????????? ??????'})
            lst = state.get(bucket, [])
            if idx < 0 or idx >= len(lst):
                return self.send_json(404, {'ok': False, 'error': '??????? ?? ??????'})
            item = lst[idx]
            new_hidden = not bool(item.get('hidden'))
            item['hidden'] = new_hidden
            save_state(state)
            return self.send_json(200, {'ok': True, 'hidden': new_hidden, 'state': state_response(state, auth_user)})

        if path == '/api/pin_gift':
            idx = int(payload.get('index', -1))
            gifts = state.get('owned_gifts', [])
            if not 0 <= idx < len(gifts):
                return self.send_json(404, {'ok': False, 'error': 'Подарок не найден'})
            cur = bool(gifts[idx].get('pinned'))
            if not cur and sum(1 for g in gifts if g.get('pinned')) >= 6:
                return self.send_json(400, {'ok': False, 'error': 'Можно закрепить максимум 6 подарков на фоне'})
            gifts[idx]['pinned'] = not cur
            save_state(state)
            return self.send_json(200, {'ok': True, 'pinned': gifts[idx]['pinned'], 'state': state_response(state, auth_user)})

        if path in ('/api/farm/state', '/api/farm/tap', '/api/farm/upgrade', '/api/farm/daily'):
            now_ts = time.time()
            farm = state['user'].setdefault('farm', {
                'energy': 100, 'max_energy': 100, 'tap_lvl': 1, 'energy_lvl': 1,
                'regen_lvl': 1, 'rig_lvl': 0, 'total_mined': 0.0, 'last_ts': now_ts
            })
            last_ts = float(farm.get('last_ts') or now_ts)
            dt = max(0.0, min(3600.0, now_ts - last_ts))
            regen_rate = 0.20 + (farm.get('regen_lvl', 1) - 1) * 0.10
            max_e = 40 + (farm.get('energy_lvl', 1) - 1) * 10
            farm['max_energy'] = max_e
            farm['energy'] = min(max_e, float(farm.get('energy', max_e)) + dt * regen_rate)

            # Passive rig income (hard/slow: 0.05 TON/min per rig level, capped at 1h offline)
            rig_lvl = int(farm.get('rig_lvl', 0))
            passive_earned = 0.0
            if rig_lvl > 0:
                pending = farm.get('passive_remainder', 0) + dt / 60 * rig_lvl * 0.02
                passive_earned = math.floor(pending * 10_000) / 10_000
                farm['passive_remainder'] = pending - passive_earned
                state['user']['ton_balance'] = round(state['user']['ton_balance'] + passive_earned, 4)
                farm['total_mined'] = round(float(farm.get('total_mined', 0)) + passive_earned, 4)

            farm['last_ts'] = now_ts

            if path == '/api/farm/daily':
                last_daily = float(farm.get('last_daily', 0) or 0)
                rem = 86400 - (now_ts - last_daily)
                if rem > 0:
                    hrs = int(rem // 3600)
                    mins = int((rem % 3600) // 60)
                    return self.send_json(400, {'ok': False, 'error': f'Следующий бонус будет доступен через {hrs} ч {mins} мин'})
                bonus = 0.25
                farm['last_daily'] = now_ts
                farm['total_mined'] = round(float(farm.get('total_mined', 0)) + bonus, 4)
                state['user']['ton_balance'] = round(state['user']['ton_balance'] + bonus, 4)
                state['history'].insert(0, {'time': now, 'action': 'Daily Mining Bonus', 'amount': f'+{bonus} TON'})
                save_state(state)
                return self.send_json(200, {'ok': True, 'bonus': bonus, 'state': state})

            if path == '/api/farm/tap':
                taps = max(1, min(10, int(payload.get('taps', 1) or 1)))
                avail = int(farm['energy'])
                used = min(taps, avail)
                if used <= 0:
                    save_state(state)
                    return self.send_json(400, {'ok': False, 'error': 'Нет энергии! Подождите восстановления.', 'state': state})
                tap_reward = 0.001 + (farm.get('tap_lvl', 1) - 1) * 0.0005
                gained = round(used * tap_reward, 4)
                farm['energy'] = round(farm['energy'] - used, 2)
                farm['total_mined'] = round(float(farm.get('total_mined', 0)) + gained, 4)
                state['user']['ton_balance'] = round(state['user']['ton_balance'] + gained, 4)
                save_state(state)
                return self.send_json(200, {'ok': True, 'gained': gained, 'state': state})

            if path == '/api/farm/upgrade':
                kind = payload.get('kind')
                base_costs = {'tap_lvl': 15, 'energy_lvl': 20, 'regen_lvl': 25, 'rig_lvl': 100}
                if kind not in base_costs:
                    return self.send_json(400, {'ok': False, 'error': 'Unknown upgrade'})
                lvl = int(farm.get(kind, 1 if kind != 'rig_lvl' else 0))
                cost = round(base_costs[kind] * (2.5 ** (lvl if kind == 'rig_lvl' else lvl - 1)), 2)
                if state['user']['ton_balance'] < cost:
                    return self.send_json(400, {'ok': False, 'error': f'Нужно {cost} TON'})
                state['user']['ton_balance'] = round(state['user']['ton_balance'] - cost, 4)
                farm[kind] = lvl + 1
                if kind == 'energy_lvl':
                    farm['max_energy'] = 40 + (farm['energy_lvl'] - 1) * 10
                state['history'].insert(0, {'time': now, 'action': f'Miner Upgrade: {kind} → Lv.{lvl + 1}', 'amount': f'-{cost} TON'})
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            save_state(state)
            return self.send_json(200, {'ok': True, 'passive_earned': passive_earned, 'state': state})


        if path == '/api/open_case':
            case_id = payload.get('case_id', 'obsidian')
            case_obj = next((case for case in build_all_cases() if case['id'] == case_id), None)
            if case_obj is None:
                # Keep IDs accepted by older clients.
                case_obj = {
                    'numbers': {'price': 1500, 'cat': 'number'},
                    'tags': {'price': 1800, 'cat': 'username'},
                }.get(case_id)
            if case_obj is None:
                return self.send_json(400, {'ok': False, 'error': 'Кейс не найден'})
            today = timestamp.date().isoformat()
            if case_id == 'daily' and state.get('daily_case_date') == today:
                return self.send_json(409, {'ok': False, 'error': 'Бесплатный кейс уже открыт сегодня'})
            try:
                count = int(payload.get('count') or 1)
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': 'Некорректное количество кейсов'})
            if count not in (1, 2, 5, 10, 15, 20):
                return self.send_json(400, {'ok': False, 'error': 'Доступно: 1, 2, 5, 10, 15 или 20 кейсов'})
            if case_id == 'daily' and count != 1:
                return self.send_json(400, {'ok': False, 'error': 'Ежедневный кейс можно открыть только 1 раз'})
            cost = case_obj['price']
            if 'price' in payload and parse_amount(payload['price']) != cost:
                return self.send_json(409, {'ok': False, 'error': 'Цена кейса изменилась. Обновите страницу.'})
            total_cost = round(cost * count, 4)
            if state['user']['ton_balance'] < total_cost:
                return self.send_json(400, {'ok': False, 'error': 'Недостаточно TON на балансе'})

            state['user']['ton_balance'] = round(state['user']['ton_balance'] - total_cost, 4)
            reward_weights = case_obj.get('reward_weights')
            taken_gifts, taken_nums, taken_unames = get_taken_sets(state)
            drops = []
            ton_won_total = 0.0
            for _ in range(count):
                drop_kind = random.choices(list(reward_weights), weights=list(reward_weights.values()))[0] if reward_weights else case_obj['cat']
                if case_id == 'daily':
                    rarity = 'Uncommon' if drop_kind == 'gift' else 'Common'
                    val = round(random.uniform(*DAILY_CASE_BONUS), 2) if drop_kind == 'ton' else 0
                else:
                    weights = [weight for weight, _ in CASE_REWARDS.values()]
                    rarity = random.choices(list(CASE_REWARDS), weights=weights)[0]
                    val = round(cost * CASE_REWARDS[rarity][1], 2)

                if drop_kind == 'ton':
                    state['user']['ton_balance'] = round(state['user']['ton_balance'] + val, 4)
                    ton_won_total = round(ton_won_total + val, 4)
                    drop = {'kind': 'ton', 'title': f'+{val:g} TON', 'rarity': rarity, 'price': val, 'thumb': ''}
                elif drop_kind == 'number':
                    pool_nums = [n for n in ['+888 0000 0001', '+888 8888 8888', '+888 1337 1337', '+888 7777 0000', '+888 0007 0007', '+888 9999 0000'] if re.sub(r'\D', '', n) not in taken_nums]
                    if pool_nums:
                        num = random.choice(pool_nums)
                    else:
                        while True:
                            num = f'+888 {random.randint(1000,9999)} {random.randint(1000,9999)}'
                            if re.sub(r'\D', '', num) not in taken_nums:
                                break
                    taken_nums.add(re.sub(r'\D', '', num))
                    drop = {'kind': 'number', 'title': num, 'rarity': rarity, 'price': val, 'backdrop': random.choice(GIFT_BACKDROPS), 'thumb': ''}
                    state['owned_numbers'].insert(0, {'number': num, 'price': val, 'acquired_at': now, 'source': f'Case ({rarity})'})
                elif drop_kind == 'username':
                    uname = pick_rare_nft_username(taken_unames)
                    taken_unames.add(uname.lower())
                    drop = {'kind': 'username', 'title': uname, 'rarity': rarity, 'price': val, 'backdrop': random.choice(GIFT_BACKDROPS), 'thumb': ''}
                    state['owned_usernames'].insert(0, {'name': uname, 'address': uname.lstrip('@') + '.t.me', 'price': val, 'acquired_at': now, 'source': f'Case ({rarity})'})
                else:
                    if case_obj.get('slug'):
                        slug = case_obj['slug']
                    elif gift_weights := case_obj.get('gift_weights'):
                        slug = random.choices(list(gift_weights), weights=list(gift_weights.values()))[0]
                    else:
                        slug = random.choice(case_obj['gift_slugs'])
                    val = GIFT_FLOORS[slug]
                    attempts = 0
                    while True:
                        gid = random.randint(1, 99999 if attempts > 30 else 9999)
                        title = f'{slug_to_title(slug)} #{gid}'
                        if title.lower() not in taken_gifts:
                            break
                        attempts += 1
                    taken_gifts.add(title.lower())
                    model = random.choice(GIFT_MODELS)
                    backdrop = random.choice(GIFT_BACKDROPS)
                    thumb = f'/file/gifts/{slug}/thumb.webp'
                    drop = {'kind': 'gift', 'title': title, 'slug': slug, 'model': model, 'backdrop': backdrop, 'backdrop_bg': BACKDROP_STYLES[backdrop], 'rarity': rarity, 'price': val, 'thumb': thumb}
                    state['owned_gifts'].insert(0, {
                        'slug': slug, 'title': title, 'model': model, 'backdrop': backdrop,
                        'backdrop_bg': BACKDROP_STYLES[backdrop], 'price': val, 'thumb': thumb,
                        'acquired_at': now, 'source': f'Case ({rarity})'
                    })
                drops.append(drop)

            if case_id == 'daily':
                state['daily_case_date'] = today
            if count == 1:
                d0 = drops[0]
                ledger_amount = f'+{d0["price"]:g} TON' if d0['kind'] == 'ton' else f'-{cost} TON' if cost else '0 TON'
                state['history'].insert(0, {'time': now, 'action': f'Case Drop [{d0["rarity"]}]: {d0["title"]}', 'amount': ledger_amount})
            else:
                state['history'].insert(0, {'time': now, 'action': f'Открыто {count}× {case_obj.get("title", case_id)}', 'amount': f'-{total_cost:g} TON'})
            save_state(state)
            best_drop = max(drops, key=lambda d: d.get('price') or 0)
            return self.send_json(200, {'ok': True, 'drop': best_drop, 'drops': drops, 'count': count, 'state': state_response(state, auth_user)})

        if path == '/api/open_case/sell':
            selection = payload.get('items')
            if not isinstance(selection, list) or not 1 <= len(selection) <= 220:
                return self.send_json(400, {'ok': False, 'error': 'Выберите призы для продажи'})
            wanted = {(item['kind'], item['title']) for item in selection
                      if isinstance(item, dict) and item.get('kind') in LOT_BUCKETS and isinstance(item.get('title'), str)}
            if len(wanted) != len(selection):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный список призов'})
            sold = [(bucket, item) for kind, bucket in LOT_BUCKETS.items() for item in state[bucket]
                    if (kind, asset_title(item)) in wanted and (item.get('source') or '').startswith('Case (')]
            if len(sold) != len(wanted):
                return self.send_json(409, {'ok': False, 'error': 'Один из призов уже недоступен. Проверьте профиль.'})
            payout = round(sum(round(item['price'] * BUYER_RATE, 4) for _, item in sold), 4)
            for bucket, item in sold:
                state[bucket].remove(item)
            state['user']['ton_balance'] = round(state['user']['ton_balance'] + payout, 4)
            state['history'].insert(0, {'time': now, 'action': f'Продано призов из кейса: {len(sold)}', 'amount': f'+{payout:g} TON'})
            save_state(state)
            return self.send_json(200, {'ok': True, 'payout': payout, 'state': state_response(state, auth_user)})

        if path == '/api/wallet/send':
            to_addr = (payload.get('to') or '').strip()
            amount = parse_amount(payload.get('amount') or 0, decimals=4)
            chat_id = payload.get('chat_id')
            if amount <= 0 or not (chat_id or to_addr):
                return self.send_json(400, {'ok': False, 'error': 'Укажите получателя и сумму > 0'})

            request_id = payload.get('request_id')
            transfer_request = None
            if request_id:
                if not isinstance(request_id, str) or not re.fullmatch(r'[0-9a-f]{32}', request_id):
                    return self.send_json(400, {'ok': False, 'error': 'Некорректный номер операции'})
                transfer_request = {'id': request_id, 'chat_id': chat_id, 'to': to_addr if not chat_id else '', 'amount': amount}
                previous = next((entry for entry in state['history']
                                 if (entry.get('transfer_request') or {}).get('id') == request_id), None)
                if previous:
                    if previous['transfer_request'] != transfer_request:
                        return self.send_json(409, {'ok': False, 'error': 'Условия перевода изменились'})
                    return self.send_json(200, {
                        'ok': True, 'state': state_response(state, auth_user), 'chat_id': previous.get('receipt_chat_id'),
                    })

            chat = None
            recipient = None
            sender = state['user']['username']
            if chat_id:
                chat = db.get_shared_chat(chat_id)
                if chat:
                    member_ids = chat.get('member_ids', [])
                    if chat.get('type') != 'dm' or uid not in member_ids or len(member_ids) != 2:
                        return self.send_json(404, {'ok': False, 'error': 'Личный чат не найден'})
                    peer_id = next((member for member in member_ids if member != uid), None)
                    recipient = db.registered_users().get(peer_id)
                else:
                    legacy = next((c for c in state['chats'] if c['id'] == chat_id and c.get('type') == 'dm'), None)
                    members = {member.lower() for member in legacy.get('members', [])} if legacy else set()
                    if sender.lower() in members and len(members) == 2:
                        recipient = registered_user(next(iter(members - {sender.lower()})))
                if not recipient:
                    return self.send_json(404, {'ok': False, 'error': 'Получатель в личном чате не найден'})
            elif to_addr.startswith('@'):
                recipient = registered_user(to_addr)
                if not recipient:
                    return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})

            if recipient and recipient['id'] == uid:
                return self.send_json(400, {'ok': False, 'error': 'Нельзя перевести TON самому себе'})

            total = round(amount + 0.005, 4)
            if state['user']['ton_balance'] < total:
                return self.send_json(400, {'ok': False, 'error': 'Недостаточно TON с учётом комиссии'})

            destination = recipient['username'] if recipient else to_addr
            debit = {'time': now, 'action': f'Перевод {amount:g} TON → {destination} (комиссия 0.005 TON)',
                     'amount': f'-{total:g} TON'}
            if transfer_request:
                debit['transfer_request'] = transfer_request
            state['user']['ton_balance'] = round(state['user']['ton_balance'] - total, 4)
            state['history'].insert(0, debit)

            receipt_chat_id = None
            if recipient:
                recipient_state = db.load_user_state(recipient['id'], merge_defaults, DEFAULT_STATE)
                recipient_state['user']['ton_balance'] = round(recipient_state['user']['ton_balance'] + amount, 4)
                recipient_state['history'].insert(0, {
                    'time': now, 'action': f'Получено {amount:g} TON от {sender}', 'amount': f'+{amount:g} TON',
                })
                chat = chat or direct_chat(state, recipient, recipient_state)
                receipt_chat_id = chat['id']
                if transfer_request:
                    debit['receipt_chat_id'] = receipt_chat_id
                from_w = state['user'].get('wallet') or full_wallet_addr(sender)
                to_w = recipient_state['user'].get('wallet') or full_wallet_addr(destination)
                tx_id = uuid.uuid4().hex[:12].upper()
                chat['messages'].append({
                    'id': 'm_' + uuid.uuid4().hex,
                    'from_user_id': uid, 'from': sender, 'from_name': state['user']['name'],
                    'type': 'ton_transfer',
                    'transfer': {
                        'amount': amount, 'to': destination, 'from': sender,
                        'from_wallet': from_w, 'to_wallet': to_w, 'fee': 0.005, 'tx_id': tx_id,
                    },
                    'text': f'💎 Перевод: {amount:g} TON для {destination}', 'time': hhmm,
                })
                save_accounts({uid: state, recipient['id']: recipient_state}, chat=chat)
            else:
                save_state(state)

            return self.send_json(200, {
                'ok': True, 'state': state_response(state, auth_user), 'chat_id': receipt_chat_id,
            })

        if path == '/api/wallet/swap':
            from_coin = payload.get('from', 'TON')
            to_coin = payload.get('to', 'USDT')
            try:
                amt = parse_amount(payload.get('amount', 0) or 0, decimals=6)
            except (TypeError, ValueError):
                amt = 0
            if amt <= 0:
                return self.send_json(400, {'ok': False, 'error': 'Укажите сумму > 0'})
            if from_coin not in BASE_CRYPTO_COINS or to_coin not in BASE_CRYPTO_COINS or from_coin == to_coin:
                return self.send_json(400, {'ok': False, 'error': 'Выберите две разные монеты'})
            rates_now, _ = get_rates_snapshot()
            fkey, _, f_dec, _ = BASE_CRYPTO_COINS[from_coin]
            tkey, _, t_dec, _ = BASE_CRYPTO_COINS[to_coin]
            f_usd = rates_now[from_coin]
            t_usd = rates_now[to_coin]
            cur_bal = float(state['user'].get(fkey, 0) or 0)
            if cur_bal < amt:
                return self.send_json(400, {'ok': False, 'error': f'Недостаточно {from_coin}'})
            usd_val = amt * f_usd
            got = int(usd_val / t_usd) if t_dec == 0 else round(usd_val / t_usd, t_dec)
            if got <= 0:
                return self.send_json(400, {'ok': False, 'error': 'Сумма обмена слишком мала'})
            state['user'][fkey] = round(cur_bal - amt, f_dec) if f_dec > 0 else int(cur_bal - amt)
            state['user'][tkey] = round(float(state['user'].get(tkey, 0) or 0) + got, t_dec) if t_dec > 0 else int(state['user'].get(tkey, 0) + got)
            state['history'].insert(0, {'time': now, 'action': f'Swap {amt:g} {from_coin} -> {got} {to_coin}', 'amount': f'{amt:g} {from_coin}'})
            save_state(state)
            return self.send_json(200, {'ok': True, 'state': state})

        if path == '/api/wallet/stake':
            try:
                amt = parse_amount(payload.get('amount', 0) or 0, decimals=4)
            except (TypeError, ValueError):
                amt = 0
            mode = payload.get('mode', 'stake')
            if amt <= 0:
                return self.send_json(400, {'ok': False, 'error': 'Укажите сумму > 0'})
            if mode == 'stake':
                if state['user']['ton_balance'] < amt:
                    return self.send_json(400, {'ok': False, 'error': 'Недостаточно TON'})
                state['user']['ton_balance'] = round(state['user']['ton_balance'] - amt, 4)
                state['user']['staked_ton'] = round(state['user'].get('staked_ton', 0) + amt, 4)
                state['history'].insert(0, {'time': now, 'action': f'Staked {amt:g} TON (Tonstakers 4.2% APY)', 'amount': f'-{amt:g} TON'})
            elif mode == 'unstake':
                if state['user'].get('staked_ton', 0) < amt:
                    return self.send_json(400, {'ok': False, 'error': 'Недостаточно в стейкинге'})
                state['user']['staked_ton'] = round(state['user'].get('staked_ton', 0) - amt, 4)
                state['user']['ton_balance'] = round(state['user']['ton_balance'] + amt, 4)
                state['history'].insert(0, {'time': now, 'action': f'Unstaked {amt:g} TON', 'amount': f'+{amt:g} TON'})
            else:
                return self.send_json(400, {'ok': False, 'error': 'Выберите пополнение или вывод из стейкинга'})
            save_state(state)
            return self.send_json(200, {'ok': True, 'state': state})

        if path == '/api/wallet/battery':
            if state['user']['ton_balance'] < 5:
                return self.send_json(400, {'ok': False, 'error': 'Нужно 5 TON'})
            state['user']['ton_balance'] = round(state['user']['ton_balance'] - 5, 4)
            state['user']['battery_charges'] = int(state['user'].get('battery_charges', 0)) + 250
            state['history'].insert(0, {'time': now, 'action': 'Tonkeeper Battery +250 charges', 'amount': '-5 TON'})
            save_state(state)
            return self.send_json(200, {'ok': True, 'state': state})

        if path == '/api/buyer_bot':
            action = payload.get('action')
            chat = next((c for c in state['chats'] if c['id'] == 'buyer_bot'), None)
            if not chat:
                return self.send_json(404, {'ok': False, 'error': 'Buyer bot not found'})

            def buyer_post(text, buttons=None):
                m = {'id': 'buy_' + uuid.uuid4().hex, 'from': '@LowballBuyerBot', 'from_name': 'Lowball Buyer Bot', 'text': text, 'time': hhmm}
                if buttons:
                    m['buttons'] = buttons
                chat['messages'].append(m)

            if action == 'buyer_scan':
                btns = []
                offers = {}
                for bucket, limit in (('owned_gifts', 4), ('owned_numbers', 3), ('owned_usernames', 3)):
                    for index, item in enumerate(state[bucket]):
                        price = round(float(item.get('price', 0) or 0) * BUYER_RATE, 4)
                        if not math.isfinite(price) or price <= 0:
                            continue
                        offer_id = uuid.uuid4().hex
                        offers[offer_id] = {'bucket': bucket, 'item': item, 'price': price}
                        if index < limit:
                            btns.append([{'text': f'Продать {asset_title(item)} за {price} TON',
                                          'action': 'buyer_sell', 'offer_id': offer_id}])
                state['buyer_offers'] = offers
                if not offers:
                    buyer_post('У тебя пока нет активов для скупки! Открой кейсы или зафарми в майнере.', [[{'text': 'Проверить снова', 'action': 'buyer_scan'}]])
                else:
                    total = round(sum(offer['price'] for offer in offers.values()), 4)
                    batch_id = uuid.uuid4().hex
                    state['buyer_batch_id'] = batch_id
                    btns.insert(0, [{'text': f'Продать всё ({len(offers)}) за {total:g} TON',
                                     'action': 'buyer_sell_all', 'offer_id': batch_id}])
                    btns.append([{'text': 'Пересчитать офферы', 'action': 'buyer_scan'}])
                    buyer_post(f'Выкупаю за {BUYER_RATE:.0%} оценки предмета.', btns)
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            if action == 'buyer_sell_all':
                offers = state.get('buyer_offers', {})
                if not offers or payload.get('offer_id') != state.get('buyer_batch_id'):
                    return self.send_json(409, {'ok': False, 'error': 'Запросите новую оценку коллекции'})
                if any(offer['item'] not in state[offer['bucket']] for offer in offers.values()):
                    return self.send_json(409, {'ok': False, 'error': 'Инвентарь изменился. Запросите новую оценку.'})
                total = round(sum(offer['price'] for offer in offers.values()), 4)
                for offer in offers.values():
                    state[offer['bucket']].remove(offer['item'])
                state['buyer_offers'] = {}
                state.pop('buyer_batch_id', None)
                state['user']['ton_balance'] = round(state['user']['ton_balance'] + total, 4)
                state['history'].insert(0, {'time': now, 'action': f'Скупщик: продано {len(offers)} активов', 'amount': f'+{total:g} TON'})
                buyer_post(f'Продано {len(offers)} активов. На баланс зачислено {total:g} TON.',
                           [[{'text': 'Оценить оставшиеся активы', 'action': 'buyer_scan'}]])
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            if action == 'buyer_sell':
                offer_id = payload.get('offer_id')
                offers = state.get('buyer_offers', {})
                offer = offers.get(offer_id)
                if not offer or offer['item'] not in state[offer['bucket']]:
                    return self.send_json(409, {'ok': False, 'error': 'Предложение устарело. Оцените активы заново.'})
                state[offer['bucket']].remove(offer['item'])
                del offers[offer_id]
                state.pop('buyer_batch_id', None)
                title = asset_title(offer['item'])
                offer_p = offer['price']
                state['user']['ton_balance'] = round(state['user']['ton_balance'] + offer_p, 4)
                state['history'].insert(0, {'time': now, 'action': f'Sold to BuyerBot: {title}', 'amount': f'+{offer_p} TON'})
                buyer_chat = next((c for c in state['chats'] if c['id'] == 'buyer_bot'), None)
                if buyer_chat is not None:
                    buyer_chat['messages'].append({
                        'id': 'm_' + uuid.uuid4().hex,
                        'from': '@LowballBuyerBot',
                        'from_name': 'Lowball Buyer Bot',
                        'type': 'bot_deal',
                        'deal': {
                            'direction': 'sell',
                            'title': title,
                            'amount': offer_p,
                            'thumb': offer['item'].get('thumb', ''),
                            'backdrop_bg': offer['item'].get('backdrop_bg', ''),
                            'bot_name': 'Lowball Buyer Bot',
                            'tx_id': uuid.uuid4().hex[:10].upper(),
                        },
                        'text': f'💸 Сделка закрыта! Купил {title} за {offer_p} TON.',
                        'time': hhmm,
                    })
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            return self.send_json(400, {'ok': False, 'error': 'Unknown buyer action'})

        if path in ('/api/upgrade', '/api/upgrade/preview'):
            is_preview = path.endswith('/preview')
            stake_type = payload.get('stake_type', 'ton')
            mult = float(payload.get('multiplier', 2.0) or 2.0)
            if mult not in (1.5, 2.0, 3.0, 5.0, 10.0, 20.0):
                return self.send_json(400, {'ok': False, 'error': 'Выберите доступный множитель'})
            target_kind = payload.get('target_kind', 'gift')
            if target_kind not in ('ton', 'usdt', 'gift', 'number', 'username') or (
                is_preview and target_kind not in LOT_BUCKETS
            ):
                return self.send_json(400, {'ok': False, 'error': 'Выберите приз для апгрейда'})

            wallet_field = None
            stake_items = []
            if stake_type in ('ton', 'usdt', 'stars'):
                currency, wallet_field, decimals, minimum, rate = {
                    'ton': ('TON', 'ton_balance', 4, 0.1, 1),
                    'usdt': ('USDT', 'usdt_balance', 2, 0.08, 1 / 0.76),
                    'stars': ('Stars', 'stars_balance', 0, 7, STAR_TON_RATE),
                }[stake_type]
                amount = parse_amount(payload.get('amount') or 0, decimals=decimals)
                if amount < minimum or state['user'][wallet_field] < amount:
                    return self.send_json(400, {'ok': False, 'error': f'Недостаточно {currency} или неверная сумма'})
                stake_val = amount * rate
                stake_label = f'{amount:g} {currency}'
            elif stake_type == 'owned_assets':
                selection = payload.get('stake_items')
                if not isinstance(selection, list) or not selection:
                    return self.send_json(400, {'ok': False, 'error': 'Выберите активы для ставки'})
                requested = {(item['bucket'], item['title']) for item in selection if isinstance(item, dict)
                             and item.get('bucket') in LOT_BUCKETS.values() and isinstance(item.get('title'), str)}
                if len(requested) != len(selection):
                    return self.send_json(400, {'ok': False, 'error': 'Некорректный список активов'})
                stake_items = [(bucket, item) for bucket in LOT_BUCKETS.values() for item in state[bucket]
                               if (bucket, asset_title(item)) in requested]
                if len(stake_items) != len(requested):
                    return self.send_json(409, {'ok': False, 'error': 'Инвентарь изменился. Выберите активы заново.'})
                values = [float(item.get('price') or 0) for _, item in stake_items]
                if any(not math.isfinite(value) or value <= 0 for value in values):
                    return self.send_json(400, {'ok': False, 'error': 'У одного из активов нет оценки'})
                stake_val = math.fsum(values)
                stake_label = next(iter(requested))[1] if len(stake_items) == 1 else f'{len(stake_items)} актива'
            elif stake_type in LOT_BUCKETS.values():
                idx = int(payload.get('index', -1))
                if not 0 <= idx < len(state[stake_type]):
                    return self.send_json(400, {'ok': False, 'error': 'Выберите предмет из инвентаря'})
                item = state[stake_type][idx]
                stake_items = [(stake_type, item)]
                stake_label = asset_title(item)
                if 'stake_title' in payload and stake_label != payload['stake_title']:
                    return self.send_json(409, {'ok': False, 'error': 'Инвентарь изменился. Выберите предмет заново.'})
                stake_val = float(item.get('price', 0) or 0)
                if not math.isfinite(stake_val) or stake_val <= 0:
                    return self.send_json(400, {'ok': False, 'error': 'У предмета нет оценки для апгрейда'})
            else:
                return self.send_json(400, {'ok': False, 'error': 'Выберите ставку для апгрейда'})

            win_val = round(stake_val * mult, 4)
            if win_val <= 0:
                return self.send_json(400, {'ok': False, 'error': 'Ставка слишком мала для апгрейда'})
            if target_kind == 'number' and win_val < NUMBER_MIN_VALUE:
                return self.send_json(400, {'ok': False, 'error': f'Для приза +888 нужно от {NUMBER_MIN_VALUE} TON (ставка × множитель)'})

            identity = tuple(sorted((bucket, asset_title(item)) for bucket, item in stake_items)) or stake_label
            terms = (state['user']['username'], target_kind, stake_type, identity, stake_val, mult)
            preview_id = payload.get('preview_id')
            preview = UPGRADE_PREVIEWS.get(preview_id) if preview_id else None
            target = None
            if target_kind in LOT_BUCKETS:
                taken = get_taken_sets(state)
                if preview_id and not is_preview:
                    if not preview or preview[0] != terms or upgrade_target_taken(target_kind, preview[1]['title'], taken):
                        return self.send_json(409, {'ok': False, 'error': 'Предпросмотр устарел. Подберите приз заново.'})
                    target = preview[1]
                else:
                    previous_slug = preview[1].get('slug') if is_preview and preview and preview[0][0] == terms[0] else None
                    target = new_upgrade_target(target_kind, taken, win_val, previous_slug)
                    if target is None:
                        return self.send_json(400, {'ok': False, 'error': 'Нет подарка по такой цене. Уменьшите множитель или выберите TON.'})

            prize_value = target['price'] if target_kind == 'gift' else win_val
            win_chance = min(0.85, 0.90 * stake_val / prize_value)
            winning_units = max(1, round(win_chance * UPGRADE_ROLL_SCALE))
            display_chance = winning_units * 100 / UPGRADE_ROLL_SCALE
            if is_preview:
                new_id = uuid.uuid4().hex
                if len(UPGRADE_PREVIEWS) >= 100:
                    del UPGRADE_PREVIEWS[next(iter(UPGRADE_PREVIEWS))]
                UPGRADE_PREVIEWS[new_id] = (terms, target)
                return self.send_json(200, {
                    'ok': True, 'preview_id': new_id, 'item': {**target, 'price': prize_value}, 'chance': display_chance,
                })

            if wallet_field:
                remaining = state['user'][wallet_field] - amount
                state['user'][wallet_field] = int(remaining) if stake_type == 'stars' else round(remaining, 4)
            else:
                for bucket, item in stake_items:
                    state[bucket].remove(item)

            flip = bool(payload.get("flip", False))
            roll = secrets.randbelow(UPGRADE_ROLL_SCALE)
            won = roll >= UPGRADE_ROLL_SCALE - winning_units if flip else roll < winning_units
            roll_pct = roll * 100 / UPGRADE_ROLL_SCALE
            roll_deg = roll * 360 / UPGRADE_ROLL_SCALE
            result_item = None

            if won:
                if target_kind == 'ton':
                    state['user']['ton_balance'] = round(state['user']['ton_balance'] + win_val, 4)
                    result_item = {'title': f'+{win_val} TON', 'price': win_val, 'thumb': ''}
                elif target_kind == 'usdt':
                    win_usd = round(win_val * 0.76, 2)
                    state['user']['usdt_balance'] = round(state['user'].get('usdt_balance', 0) + win_usd, 4)
                    result_item = {'title': f'+${win_usd}', 'price': win_val, 'thumb': ''}
                else:
                    result_item = {**target, 'price': prize_value}
                    title = target['title']
                    if target_kind == 'number':
                        item = {'number': title}
                    elif target_kind == 'username':
                        item = {'name': title, 'address': title.lstrip('@') + '.t.me'}
                    else:
                        item = target
                    state[LOT_BUCKETS[target_kind]].insert(0, {
                        **item, 'price': prize_value, 'acquired_at': now, 'source': f'Upgrader {mult:g}x',
                    })
                amt_lbl = f'+{win_val} TON' if target_kind == 'ton' else (result_item['title'] if target_kind == 'usdt' else f'{prize_value:g} TON (NFT)')
                state['history'].insert(0, {'time': now, 'action': f'Upgrader WIN {mult:g}x: {stake_label} -> {result_item["title"]}', 'amount': amt_lbl})
            else:
                state['history'].insert(0, {'time': now, 'action': f'Upgrader LOST {mult:g}x: {stake_label}', 'amount': '0 TON'})

            state['history'][0]['upgrade_draw'] = {'roll': roll_pct, 'chance': display_chance, 'flip': flip}
            save_state(state)
            if target is not None and preview_id:
                del UPGRADE_PREVIEWS[preview_id]
            return self.send_json(200, {
                'ok': True, 'won': won, 'chance': display_chance, 'roll': roll_pct,
                'roll_deg': roll_deg, 'flip': flip, 'result': result_item, 'state': state,
            })

        if path == '/api/bot/action':
            action = payload.get('action')
            chat = next((c for c in state['chats'] if c['id'] == 'dealer_bot'), None)
            if not chat:
                return self.send_json(404, {'ok': False, 'error': 'Bot chat not found'})

            taken_gifts, taken_nums, taken_unames = get_taken_sets(state)
            slugs = [slug for slug in list_gift_slugs() if slug in GIFT_FLOORS]

            def bot_post(text, buttons=None, card=None, gallery=None):
                msg = {
                    'id': 'bot_' + uuid.uuid4().hex,
                    'from': '@FragmentDealerBot',
                    'from_name': 'Fragment Dealer Bot',
                    'text': text,
                    'time': hhmm,
                }
                if buttons:
                    msg['buttons'] = buttons
                if card:
                    msg['card'] = card
                if gallery:
                    msg['gallery'] = gallery
                chat['messages'].append(msg)

            if action == 'choose_nft_catalog' or (action == 'offer_gift' and not payload.get('slug') and not payload.get('random_nft')):
                page = max(0, int(payload.get('page', 0) or 0))
                per_page = 12
                total_pages = max(1, (len(slugs) + per_page - 1) // per_page)
                page = min(page, total_pages - 1)
                chunk = slugs[page * per_page:(page + 1) * per_page]
                gallery = [{'slug': s, 'title': slug_to_title(s), 'thumb': f'/file/gifts/{s}/thumb.webp'} for s in chunk]
                nav = []
                if page > 0:
                    nav.append({'text': '◀ Назад', 'action': 'choose_nft_catalog', 'page': page - 1})
                if page + 1 < total_pages:
                    nav.append({'text': 'Вперёд ▶', 'action': 'choose_nft_catalog', 'page': page + 1})
                btns = []
                if nav:
                    btns.append(nav)
                btns.append([{'text': '🎲 Случайный NFT', 'action': 'offer_gift', 'random_nft': 1}])
                bot_post(f'🎁 Выбери коллекцию NFT (стр. {page + 1}/{total_pages}):', buttons=btns, gallery=gallery)
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            if action in ('offer_gift', 'offer_number', 'offer_username'):
                overprice = round(random.uniform(1.06, 1.28), 2)
                pct = int((overprice - 1.0) * 100)
                if action == 'offer_gift':
                    req_slug = (payload.get('slug') or '').strip().lower()
                    slug = req_slug if req_slug in slugs else random.choice(slugs)
                    while True:
                        gid = random.randint(1, 9999)
                        title = f'{slug_to_title(slug)} #{gid}'
                        if title.lower() not in taken_gifts:
                            break
                    base_val = GIFT_FLOORS[slug]
                    ask = round(base_val * overprice, 2)
                    model = random.choice(GIFT_MODELS)
                    backdrop = random.choice(GIFT_BACKDROPS)
                    thumb = f'/file/gifts/{slug}/thumb.webp'
                    offer = {'id': 'off_' + uuid.uuid4().hex[:8], 'kind': 'gift', 'title': title, 'slug': slug, 'model': model, 'backdrop': backdrop, 'price': ask, 'base_val': base_val, 'thumb': thumb}
                    state.setdefault('bot_offers', {})[offer['id']] = offer
                    card = {'title': title, 'subtitle': f'{model} · {backdrop}', 'thumb': thumb, 'backdrop_bg': BACKDROP_STYLES[backdrop]}
                    bot_post(
                        f'🎁 Лот: {title} ({model} · {backdrop})\nРынок: ~{base_val} TON\nЦена бота: {ask} TON (оверпрайс +{pct}%)',
                        buttons=[
                            [{'text': f'Выкупить за {ask} TON', 'action': 'buy_offer', 'offer_id': offer['id']}],
                            [{'text': f'Ещё {slug_to_title(slug)}', 'action': 'offer_gift', 'slug': slug}, {'text': 'Все коллекции', 'action': 'choose_nft_catalog'}]
                        ],
                        card=card
                    )
                elif action == 'offer_number':
                    while True:
                        num = f'+888 {random.randint(1000,9999)} {random.randint(1000,9999)}'
                        if re.sub(r'\D', '', num) not in taken_nums:
                            break
                    base_val = random.randint(NUMBER_MIN_VALUE, 1800)
                    ask = round(base_val * overprice, 2)
                    offer = {'id': 'off_' + uuid.uuid4().hex[:8], 'kind': 'number', 'title': num, 'price': ask, 'base_val': base_val}
                    state.setdefault('bot_offers', {})[offer['id']] = offer
                    bot_post(f'📱 Номер: {num}\nРынок: ~{base_val} TON\nЦена бота: {ask} TON (оверпрайс +{pct}%)', [[{'text': f'Выкупить за {ask} TON', 'action': 'buy_offer', 'offer_id': offer['id']}], [{'text': 'Другой номер', 'action': 'offer_number'}]])
                else:
                    while True:
                        uname = f'@vip{random.randint(10,999)}'
                        if uname.lower() not in taken_unames:
                            break
                    base_val = random.randint(250, 2200)
                    ask = round(base_val * overprice, 2)
                    offer = {'id': 'off_' + uuid.uuid4().hex[:8], 'kind': 'username', 'title': uname, 'price': ask, 'base_val': base_val}
                    state.setdefault('bot_offers', {})[offer['id']] = offer
                    bot_post(f'💎 Юзернейм: {uname}\nРынок: ~{base_val} TON\nЦена бота: {ask} TON (оверпрайс +{pct}%)', [[{'text': f'Выкупить за {ask} TON', 'action': 'buy_offer', 'offer_id': offer['id']}], [{'text': 'Другой юзер', 'action': 'offer_username'}]])
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            if action == 'buy_offer':
                oid = payload.get('offer_id')
                taken_gifts, taken_nums, taken_unames = get_taken_sets(state, exclude_offer_id=oid)
                offer = state.get('bot_offers', {}).get(oid)
                if not offer:
                    return self.send_json(404, {'ok': False, 'error': 'Оффер устарел или уже выкуплен'})
                kind = offer['kind']
                key = item_key(kind, offer['title'])
                if (
                    key in state['issued_identifiers'].get(kind, ())
                    or (kind == 'number' and key in taken_nums)
                    or (kind == 'username' and '@' + key in taken_unames)
                    or (kind == 'gift' and offer['title'].lower() in taken_gifts)
                ):
                    return self.send_json(409, {'ok': False, 'error': 'Оффер устарел, лот уже занят'})
                price = float(offer['price'])
                if kind == 'gift':
                    floor = GIFT_FLOORS.get(offer['slug'])
                    if floor is None or offer.get('base_val') != floor or price < round(floor * BUYER_RATE, 4):
                        return self.send_json(409, {'ok': False, 'error': 'Цена подарка обновилась. Запросите новый оффер.'})
                if state['user']['ton_balance'] < price:
                    return self.send_json(400, {'ok': False, 'error': f'Недостаточно TON (нужно {price} TON)'})
                state['user']['ton_balance'] = round(state['user']['ton_balance'] - price, 4)
                del state['bot_offers'][oid]
                if offer['kind'] == 'gift':
                    state['owned_gifts'].insert(0, {'slug': offer['slug'], 'title': offer['title'], 'model': offer['model'], 'backdrop': offer['backdrop'], 'backdrop_bg': BACKDROP_STYLES.get(offer['backdrop'], ''), 'price': price, 'thumb': offer['thumb'], 'acquired_at': now, 'source': 'Dealer Bot'})
                elif offer['kind'] == 'number':
                    state['owned_numbers'].insert(0, {'number': offer['title'], 'price': price, 'acquired_at': now, 'source': 'Dealer Bot'})
                else:
                    state['owned_usernames'].insert(0, {'name': offer['title'], 'address': offer['title'].lstrip('@') + '.t.me', 'price': price, 'acquired_at': now, 'source': 'Dealer Bot'})
                state['history'].insert(0, {'time': now, 'action': f'Bot Buy: {offer["title"]}', 'amount': f'-{price:g} TON'})
                dealer_chat = next((c for c in state['chats'] if c['id'] == 'dealer_bot'), None)
                if dealer_chat is not None:
                    dealer_chat['messages'].append({
                        'id': 'm_' + uuid.uuid4().hex,
                        'from': '@FragmentDealerBot',
                        'from_name': 'Fragment Dealer Bot',
                        'type': 'bot_deal',
                        'deal': {
                            'direction': 'buy',
                            'title': offer['title'],
                            'amount': price,
                            'thumb': offer.get('thumb', ''),
                            'backdrop_bg': BACKDROP_STYLES.get(offer.get('backdrop', ''), ''),
                            'bot_name': 'Fragment Dealer Bot',
                            'tx_id': uuid.uuid4().hex[:10].upper(),
                        },
                        'text': f'✅ Вы выкупили {offer["title"]} за {price} TON!',
                        'time': hhmm,
                    })
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            if action == 'buy_sniper':
                if state['user'].get('sniper_bot'):
                    bot_post('🎯 У вас уже есть Sniper-бот! Нажмите кнопку ниже, чтобы поймать дорогой подарок по лоу-прайсу.', [[{'text': 'Запустить Sniper-бота', 'action': 'run_snipe'}]])
                    save_state(state)
                    return self.send_json(200, {'ok': True, 'state': state})
                if state['user']['ton_balance'] < 250:
                    return self.send_json(400, {'ok': False, 'error': 'Нужно 250 TON для покупки Sniper-бота!'})
                state['user']['ton_balance'] = round(state['user']['ton_balance'] - 250, 4)
                state['user']['sniper_bot'] = True
                state['history'].insert(0, {'time': now, 'action': 'Bought Sniper Bot', 'amount': '-250 TON'})
                bot_post('🤖 Sniper-бот куплен! Ловите дорогие подарки по лоу-прайсу (скидка 65–80%).', [[{'text': 'Запустить Sniper-бота', 'action': 'run_snipe'}]])
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            if action == 'run_snipe':
                if not state['user'].get('sniper_bot'):
                    return self.send_json(400, {'ok': False, 'error': 'Сначала купите Sniper-бота за 250 TON!'})
                slug = random.choice(slugs)
                while True:
                    gid = random.randint(1, 9999)
                    title = f'{slug_to_title(slug)} #{gid}'
                    if title.lower() not in taken_gifts:
                        break
                market_val = GIFT_FLOORS[slug]
                low_price = round(market_val * random.uniform(0.82, 0.95), 2)
                model = random.choice(GIFT_MODELS)
                backdrop = random.choice(GIFT_BACKDROPS)
                offer = {'id': 'snp_' + uuid.uuid4().hex[:8], 'kind': 'gift', 'title': title, 'slug': slug, 'model': model, 'backdrop': backdrop, 'price': low_price, 'base_val': market_val, 'thumb': f'/file/gifts/{slug}/thumb.webp'}
                state.setdefault('bot_offers', {})[offer['id']] = offer
                bot_post(f'🎯 SNIPER ПОЙМАЛ ЛОТ ПО ЛОУ!\n{title} ({model} · {backdrop})\nРынок: ~{market_val} TON\nЦена: 🔥 {low_price} TON!', [[{'text': f'Забрать за {low_price} TON', 'action': 'buy_offer', 'offer_id': offer['id']}], [{'text': 'Искать ещё', 'action': 'run_snipe'}]])
                save_state(state)
                return self.send_json(200, {'ok': True, 'state': state})

            return self.send_json(400, {'ok': False, 'error': 'Unknown bot action'})

        if path == '/api/market/buy':
            lid = payload.get('id')
            with STATE_LOCK:
                state = load_state()
                match = next(((sid, l) for sid, l in shared_listings() if l.get('id') == lid), None)
                if not match:
                    return self.send_json(404, {'ok': False, 'error': 'Лот не найден или уже продан'})
                seller_id, lst = match
                if seller_id == auth_user['id']:
                    return self.send_json(400, {'ok': False, 'error': 'Нельзя купить собственный лот'})
                price = float(lst.get('price', 0) or 0)
                currency = lst.get('currency', 'ton')
                if currency == 'stars':
                    if state['user'].get('stars_balance', 0) < price:
                        return self.send_json(400, {'ok': False, 'error': 'Недостаточно Stars (★) на балансе'})
                else:
                    if state['user']['ton_balance'] < price:
                        return self.send_json(400, {'ok': False, 'error': 'Недостаточно TON или неверная сумма'})
                seller_state = db.load_user_state(seller_id, merge_defaults, DEFAULT_STATE)
                s_idx = next((i for i, l in enumerate(seller_state.get('listings', [])) if l.get('id') == lid), -1)
                if s_idx < 0:
                    return self.send_json(404, {'ok': False, 'error': 'Лот не найден или уже продан'})
                seller_state['listings'].pop(s_idx)
                if currency == 'stars':
                    seller_state['user']['stars_balance'] = int(seller_state['user'].get('stars_balance', 0) + price)
                    seller_state['history'].insert(0, {
                        'time': now,
                        'action': f'P2P Sale: {lst.get("title")} -> {state["user"]["username"]}',
                        'amount': f'+{price:g} ★',
                    })
                    state['user']['stars_balance'] = int(state['user'].get('stars_balance', 0) - price)
                else:
                    seller_state['user']['ton_balance'] = round(seller_state['user']['ton_balance'] + price, 4)
                    seller_state['history'].insert(0, {
                        'time': now,
                        'action': f'P2P Sale: {lst.get("title")} -> {state["user"]["username"]}',
                        'amount': f'+{price:g} TON',
                    })
                    state['user']['ton_balance'] = round(state['user']['ton_balance'] - price, 4)
                kind = lst.get('kind')
                item = copy.deepcopy(lst.get('item', {}))
                item['source'] = 'P2P Market'
                item['acquired_at'] = now
                item['price'] = price
                bucket = 'owned_usernames' if kind == 'username' else ('owned_numbers' if kind == 'number' else 'owned_gifts')
                state[bucket].insert(0, item)
                state['history'].insert(0, {'time': now, 'action': f'P2P Buy: {lst.get("title")}', 'amount': f'-{price:g} TON'})
                save_accounts({auth_user['id']: state, seller_id: seller_state})
            return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})

        if path == '/api/transfer_asset':
            bucket = payload.get('bucket')
            idx = int(payload.get('index', -1))
            to_user = (payload.get('to') or '').strip()
            if not to_user:
                return self.send_json(400, {'ok': False, 'error': 'Укажите @username получателя'})
            if not to_user.startswith('@'):
                to_user = '@' + to_user
            recipient = registered_user(to_user)
            if not recipient:
                return self.send_json(404, {'ok': False, 'error': f'Пользователь {to_user} не найден'})
            if recipient['id'] == auth_user['id']:
                return self.send_json(400, {'ok': False, 'error': 'Нельзя передать актив самому себе'})
            with STATE_LOCK:
                state = load_state()
                if bucket not in ('owned_usernames', 'owned_numbers', 'owned_gifts') or idx < 0 or idx >= len(state[bucket]):
                    return self.send_json(400, {'ok': False, 'error': 'Предмет не найден'})
                item = state[bucket].pop(idx)
                title = item.get('name') or item.get('number') or item.get('title')
                recipient_state = db.load_user_state(recipient['id'], merge_defaults, DEFAULT_STATE)
                rec_item = copy.deepcopy(item)
                rec_item['source'] = f'Transfer from {state["user"]["username"]}'
                rec_item['acquired_at'] = now
                recipient_state[bucket].insert(0, rec_item)
                recipient_state['history'].insert(0, {
                    'time': now,
                    'action': f'Received {title} <- {state["user"]["username"]}',
                    'amount': 'Gift',
                })
                state['history'].insert(0, {
                    'time': now,
                    'action': f'Transferred {title} -> {recipient["username"]}',
                    'amount': 'Gift',
                })
                chat = direct_chat(state, recipient, recipient_state)
                chat.setdefault('messages', []).append({
                    'id': 'm_' + uuid.uuid4().hex,
                    'from_user_id': auth_user['id'],
                    'from': state['user']['username'],
                    'from_name': state['user']['name'],
                    'text': f'Передан актив: {title}',
                    'time': hhmm,
                })
                save_accounts({auth_user['id']: state, recipient['id']: recipient_state}, chat=chat)
            return self.send_json(200, {'ok': True, 'state': state_response(state, auth_user)})

        if path == '/api/crash/start':
            if db.game_round(uid, 'crash'):
                return self.send_json(409, {'ok': False, 'error': 'Раунд уже запущен'})
            bet = parse_amount(payload.get('bet') or 0, decimals=4)
            auto = parse_amount(payload.get('auto') or 0, decimals=2)
            if auto and not 1.05 <= auto <= 100:
                return self.send_json(400, {'ok': False, 'error': 'Автовывод доступен от 1,05× до 100×'})
            if bet < 0.1 or state['user']['ton_balance'] < bet:
                return self.send_json(400, {'ok': False, 'error': 'Ставка от 0,1 TON в пределах баланса'})
            state['user']['ton_balance'] = round(state['user']['ton_balance'] - bet, 4)
            units = secrets.randbelow(1_000_000) + 1
            crash_at = max(1.0, min(100.0, math.floor(96_000_000 / units) / 100))
            rnd = {'bet': bet, 'crash_at': crash_at, 'started_at': time.time(), 'auto': auto}
            save_state(state, game=('crash', rnd))
            return self.send_json(200, {'ok': True, 'active': True, 'bet': bet, 'auto': auto,
                'speed': CRASH_SPEED, 'elapsed': 0, 'state': state_response(state, auth_user)})

        if path in ('/api/crash/tick', '/api/crash/cashout'):
            rnd = db.game_round(uid, 'crash')
            if not rnd:
                return self.send_json(200, {'ok': True, 'active': False})
            elapsed = max(0.0, time.time() - rnd['started_at'])
            crash_at = rnd['crash_at']
            auto = rnd.get('auto', 0)
            crash_time = math.log(crash_at) / CRASH_SPEED
            if auto and auto < crash_at and elapsed >= math.log(auto) / CRASH_SPEED:
                payout_mult = auto
            elif elapsed >= crash_time:
                payout_mult = None
            elif path.endswith('/cashout'):
                payout_mult = math.floor(math.exp(CRASH_SPEED * elapsed) * 100) / 100
            else:
                return self.send_json(200, {'ok': True, 'active': True, 'bet': rnd['bet'],
                    'auto': auto, 'speed': CRASH_SPEED, 'elapsed': elapsed})
            if payout_mult is None:
                state['history'].insert(0, {'time': now, 'action': f'Crash {crash_at:.2f}x', 'amount': f'-{rnd["bet"]:g} TON'})
                result = {'crashed': True, 'crash_at': crash_at}
            else:
                payout = round(rnd['bet'] * payout_mult, 4)
                state['user']['ton_balance'] = round(state['user']['ton_balance'] + payout, 4)
                state['history'].insert(0, {'time': now, 'action': f'Crash {payout_mult:.2f}x', 'amount': f'+{payout:g} TON'})
                result = {'crashed': False, 'mult': payout_mult, 'payout': payout}
            save_state(state, game=('crash', None))
            return self.send_json(200, {'ok': True, 'active': False, **result, 'state': state_response(state, auth_user)})

        if path == '/api/mines/status':
            game = db.game_round(uid, 'mines')
            if not game:
                return self.send_json(200, {'ok': True, 'active': False})
            mult = mines_multiplier(25, game['mines_count'], len(game['revealed']))
            return self.send_json(200, {'ok': True, 'active': True, 'bet': game['bet'],
                'mines_count': game['mines_count'], 'revealed': game['revealed'], 'mult': mult,
                'payout': round(game['bet'] * mult, 4) if game['revealed'] else 0})

        if path == '/api/mines/start':
            if db.game_round(uid, 'mines'):
                return self.send_json(409, {'ok': False, 'error': 'У вас уже открыта игра'})
            bet = parse_amount(payload.get('bet') or 0, decimals=4)
            try:
                mines_cnt = int(payload.get('mines_count') or 3)
            except (TypeError, ValueError):
                mines_cnt = 3
            if mines_cnt < 1 or mines_cnt > 24:
                return self.send_json(400, {'ok': False, 'error': 'Количество мин: от 1 до 24'})
            if bet < 0.1:
                return self.send_json(400, {'ok': False, 'error': 'Минимальная ставка 0.1 TON'})
            if state['user']['ton_balance'] < bet:
                return self.send_json(400, {'ok': False, 'error': 'Недостаточно TON на балансе'})
            state['user']['ton_balance'] = round(state['user']['ton_balance'] - bet, 4)
            mines_set = secrets.SystemRandom().sample(range(25), mines_cnt)
            game = {'bet': bet, 'mines_count': mines_cnt, 'mines_set': mines_set, 'revealed': []}
            save_state(state, game=('mines', game))
            return self.send_json(200, {'ok': True, 'bet': bet, 'mines_count': mines_cnt, 'state': state_response(state, auth_user)})

        if path == '/api/mines/pick':
            game = db.game_round(uid, 'mines')
            if not game:
                return self.send_json(400, {'ok': False, 'error': 'Сначала начните игру'})
            try:
                cell = int(payload.get('cell'))
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': 'Некорректная клетка'})
            if cell < 0 or cell >= 25 or cell in game['revealed']:
                return self.send_json(400, {'ok': False, 'error': 'Клетка уже открыта'})
            if cell in game['mines_set']:
                state['history'].insert(0, {'time': now, 'action': f'Mines 💥 ({game["mines_count"]} мин)', 'amount': f'-{game["bet"]:g} TON'})
                save_state(state, game=('mines', None))
                return self.send_json(200, {'ok': True, 'boom': True, 'mines': sorted(game['mines_set']), 'state': state_response(state, auth_user)})
            game['revealed'].append(cell)
            mult = mines_multiplier(25, game['mines_count'], len(game['revealed']))
            payout = round(game['bet'] * mult, 4)
            if len(game['revealed']) >= (25 - game['mines_count']):
                state['user']['ton_balance'] = round(state['user']['ton_balance'] + payout, 4)
                state['history'].insert(0, {'time': now, 'action': f'Mines 🏆 {mult:.2f}x', 'amount': f'+{payout:g} TON'})
                save_state(state, game=('mines', None))
                return self.send_json(200, {
                    'ok': True, 'boom': False, 'auto_cashout': True,
                    'revealed': list(game['revealed']), 'mult': mult, 'payout': payout,
                    'mines': sorted(game['mines_set']), 'state': state_response(state, auth_user),
                })
            save_state(state, game=('mines', game))
            return self.send_json(200, {'ok': True, 'boom': False, 'revealed': list(game['revealed']), 'mult': mult, 'payout': payout})

        if path == '/api/mines/cashout':
            game = db.game_round(uid, 'mines')
            if not game or not game['revealed']:
                return self.send_json(400, {'ok': False, 'error': 'Откройте хотя бы 1 клетку'})
            mult = mines_multiplier(25, game['mines_count'], len(game['revealed']))
            payout = round(game['bet'] * mult, 4)
            state['user']['ton_balance'] = round(state['user']['ton_balance'] + payout, 4)
            state['history'].insert(0, {'time': now, 'action': f'Mines 💎 {mult:.2f}x', 'amount': f'+{payout:g} TON'})
            save_state(state, game=('mines', None))
            return self.send_json(200, {
                'ok': True, 'mult': mult, 'payout': payout,
                'mines': sorted(game['mines_set']), 'state': state_response(state, auth_user),
            })

        if path == '/api/achievements/claim':
            ach_id = payload.get('id')
            claimed = state['user'].setdefault('achievements_claimed', [])
            if ach_id in claimed:
                return self.send_json(400, {'ok': False, 'error': 'Операция выполнена'})
            ACH = {
                'first_tap': (state['user'].get('farm', {}).get('total_mined', 0) >= 0.1, 1.5, 'First 0.1 TON Mined'),
                'collector_3': (len(state.get('owned_gifts', [])) >= 3, 5.0, 'Collector (3+ Gifts)'),
                'number_baron': (len(state.get('owned_numbers', [])) >= 2, 4.0, 'Number Baron (2+ Numbers)'),
                'staker': (state['user'].get('staked_ton', 0) >= 500, 3.0, 'TON Staker (500+ TON)'),
                'trader': (len(state.get('listings', [])) >= 1 or any('Listed' in h.get('action', '') for h in state.get('history', [])), 2.5, 'P2P Trader'),
            }
            if ach_id not in ACH:
                return self.send_json(404, {'ok': False, 'error': 'Unknown achievement'})
            ok_cond, reward, label = ACH[ach_id]
            if not ok_cond:
                return self.send_json(400, {'ok': False, 'error': 'Операция выполнена'})
            claimed.append(ach_id)
            state['user']['ton_balance'] = round(state['user']['ton_balance'] + reward, 4)
            state['history'].insert(0, {'time': now, 'action': f'Achievement: {label}', 'amount': f'+{reward} TON'})
            save_state(state)
            return self.send_json(200, {'ok': True, 'reward': reward, 'state': state_response(state, auth_user)})

        if path == '/api/admin/auth':
            if not is_admin_owner(auth_user):
                return self.send_json(403, {'ok': False, 'error': 'Доступ запрещён'})
            code = str(payload.get('code') or '')
            if not hmac.compare_digest(code, ADMIN_ACCESS_CODE):
                return self.send_json(403, {'ok': False, 'error': 'Неверный код доступа'})
            tok = secrets.token_hex(24)
            ADMIN_TOKENS[tok] = {'uid': auth_user['id'], 'ts': time.time()}
            return self.send_json(200, {'ok': True, 'token': tok})

        if path == '/api/admin/grant':
            if not self.verify_admin_token(auth_user):
                return self.send_json(403, {'ok': False, 'error': 'Доступ запрещён'})
            try:
                t_uid = int(payload.get('user_id'))
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный user_id'})
            if t_uid not in db.registered_users():
                return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})
            tst = db.load_user_state(t_uid, merge_defaults, DEFAULT_STATE)
            tu = tst['user']
            coins = payload.get('coins', {'TON': payload.get('ton') or 0, 'USDT': payload.get('usdt') or 0})
            if not isinstance(coins, dict) or any(symbol not in BASE_CRYPTO_COINS for symbol in coins):
                return self.send_json(400, {'ok': False, 'error': 'Выберите поддерживаемую валюту'})
            changes = []
            for symbol, amount in coins.items():
                key, _, digits, _ = BASE_CRYPTO_COINS[symbol]
                delta = float(str(amount).strip().replace(',', '.'))
                balance = tu.get(key, 0) + delta
                if not math.isfinite(delta) or not math.isfinite(balance):
                    return self.send_json(400, {'ok': False, 'error': 'Некорректная сумма'})
                tu[key] = round(max(0, balance), digits)
                if delta:
                    changes.append(f'{delta:+g} {symbol}')
            stars_d = int(payload.get('stars') or 0)
            prem_d = int(payload.get('premium_months') or 0)
            tu['stars_balance'] = max(0, int(tu.get('stars_balance', 0)) + stars_d)
            tu['premium_months'] = max(0, int(tu.get('premium_months', 0)) + prem_d)
            if stars_d:
                changes.append(f'{stars_d:+d} ★')
            if prem_d:
                changes.append(f'{prem_d:+d} мес. Premium')
            slug = payload.get('gift')
            if slug:
                if slug not in GIFT_FLOORS or slug not in list_gift_slugs():
                    return self.send_json(400, {'ok': False, 'error': 'Коллекция не найдена'})
                taken, _, _ = get_taken_sets(tst)
                issued = db.all_issued_identifiers()['gift']
                while True:
                    title = f'{slug_to_title(slug)} #{random.randint(10000, 999999)}'
                    if title.lower() not in taken and item_key('gift', title) not in issued:
                        break
                backdrop = random.choice(GIFT_BACKDROPS)
                tst['owned_gifts'].insert(0, {'slug': slug, 'title': title, 'model': random.choice(GIFT_MODELS),
                    'backdrop': backdrop, 'backdrop_bg': BACKDROP_STYLES[backdrop], 'thumb': gift_thumb(slug),
                    'price': GIFT_FLOORS[slug], 'acquired_at': now, 'source': 'Admin grant'})
                changes.append(title)
            if not changes:
                return self.send_json(400, {'ok': False, 'error': 'Укажите сумму или подарок'})
            tst['history'].insert(0, {'time': now, 'action': 'Admin grant (@owner)', 'amount': ' / '.join(changes)})
            save_accounts({t_uid: tst})
            return self.send_json(200, {'ok': True})

        if path == '/api/admin/set_password':
            if not self.verify_admin_token(auth_user):
                return self.send_json(403, {'ok': False, 'error': 'Доступ запрещён'})
            try:
                t_uid = int(payload.get('user_id'))
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный user_id'})
            new_pw = str(payload.get('password') or '').strip()
            if len(new_pw) < 4:
                return self.send_json(400, {'ok': False, 'error': 'Пароль минимум 4 символа'})
            if t_uid not in db.registered_users():
                return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})
            db.update_user_password(t_uid, new_pw)
            return self.send_json(200, {'ok': True})

        if path == '/api/admin/toggle_creator':
            if not self.verify_admin_token(auth_user):
                return self.send_json(403, {'ok': False, 'error': 'Доступ запрещён'})
            try:
                t_uid = int(payload.get('user_id'))
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный user_id'})
            u_rec = db.registered_users().get(t_uid)
            if not u_rec:
                return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})
            uname_low = u_rec['username'].lower()
            if uname_low in CREATOR_USERNAMES:
                CREATOR_USERNAMES.discard(uname_low)
            else:
                CREATOR_USERNAMES.add(uname_low)
            tst = db.load_user_state(t_uid, merge_defaults, DEFAULT_STATE)
            tst['user']['is_creator'] = uname_low in CREATOR_USERNAMES
            db.save_user_state(t_uid, tst)
            return self.send_json(200, {'ok': True, 'is_creator': tst['user']['is_creator']})

        if path == '/api/admin/ban':
            if not self.verify_admin_token(auth_user):
                return self.send_json(403, {'ok': False, 'error': 'Доступ запрещён'})
            t_uid = int(payload.get('user_id') or 0)
            u_rec = db.registered_users().get(t_uid)
            if not u_rec:
                return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})
            if u_rec['username'].lower() in CREATOR_USERNAMES:
                return self.send_json(400, {'ok': False, 'error': 'Нельзя забанить администратора'})
            tst = db.load_user_state(t_uid, merge_defaults, DEFAULT_STATE)
            desired = payload.get('banned')
            tst['user']['banned'] = desired if isinstance(desired, bool) else not bool(tst['user'].get('banned'))
            db.save_user_state(t_uid, tst)
            if tst['user']['banned']:
                db.delete_user_sessions(t_uid)
            return self.send_json(200, {'ok': True, 'banned': tst['user']['banned']})

        if path == '/api/admin/reset':
            if not self.verify_admin_token(auth_user):
                return self.send_json(403, {'ok': False, 'error': 'Доступ запрещён'})
            t_uid = int(payload.get('user_id') or 0)
            if t_uid not in db.registered_users():
                return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})
            tst = db.load_user_state(t_uid, merge_defaults, DEFAULT_STATE)
            for key, _, _, _ in BASE_CRYPTO_COINS.values():
                tst['user'][key] = 0
            tst['user']['ton_balance'] = 1.0
            tst['user']['stars_balance'] = 0
            tst['crypto_balances'] = {}
            tst['owned_gifts'] = []
            tst['owned_numbers'] = []
            tst['owned_usernames'] = []
            tst['regular_gifts'] = []
            tst['listings'] = []
            tst['history'].insert(0, {'time': now, 'action': 'Account reset by @owner', 'amount': '0 TON'})
            db.save_user_state(t_uid, tst, game=(None, None))
            return self.send_json(200, {'ok': True})

        if path == '/api/admin/delete':
            if not self.verify_admin_token(auth_user):
                return self.send_json(403, {'ok': False, 'error': 'Доступ запрещён'})
            try:
                t_uid = int(payload.get('user_id'))
            except (TypeError, ValueError):
                return self.send_json(400, {'ok': False, 'error': 'Некорректный user_id'})
            u_rec = db.registered_users().get(t_uid)
            if not u_rec:
                return self.send_json(404, {'ok': False, 'error': 'Пользователь не найден'})
            if u_rec['username'].lower() in CREATOR_USERNAMES:
                return self.send_json(400, {'ok': False, 'error': 'Нельзя удалить администратора'})
            db.delete_user(t_uid)
            return self.send_json(200, {'ok': True})

        if path == '/api/cow/status':
            game = db.game_round(uid, 'cow')
            return self.send_json(200, {'ok': True, 'active': bool(game), 'routes': COW_ROUTES,
                **(cow_view(game) if game else {})})

        if path == '/api/cow/start':
            if db.game_round(uid, 'cow'):
                return self.send_json(409, {'ok': False, 'error': 'Переход уже начат'})
            route = payload.get('route', 'normal')
            bet_type = payload.get('bet_type', 'crypto')
            if route not in COW_ROUTES or bet_type not in ('crypto', 'stars', 'nft'):
                return self.send_json(400, {'ok': False, 'error': 'Выберите маршрут и ставку'})
            risks = COW_ROUTES[route]
            multipliers = cow_multipliers(risks)
            game = {'route': route, 'lane': 0, 'bet_type': bet_type, 'risks': risks, 'multipliers': multipliers}
            if bet_type == 'nft':
                idx = int(payload.get('gift_idx', -1))
                gifts = state['owned_gifts']
                if not 0 <= idx < len(gifts) or (payload.get('gift_title') and payload['gift_title'] != gifts[idx]['title']):
                    return self.send_json(400, {'ok': False, 'error': 'Выберите подарок'})
                gift = gifts[idx]
                floor = GIFT_FLOORS.get(gift.get('slug'))
                if floor is None:
                    return self.send_json(400, {'ok': False, 'error': 'У коллекции нет оценки'})
                priced = sorted((value, slug) for slug, value in GIFT_FLOORS.items())
                rewards = []
                for multiplier in multipliers:
                    value, slug = max(pair for pair in priced if pair[0] <= floor * multiplier)
                    rewards.append({'slug': slug, 'title': slug_to_title(slug), 'label': slug_to_title(slug), 'thumb': gift_thumb(slug), 'price': value})
                gifts.pop(idx)
                game['stake_label'] = gift['title']
            else:
                coin = 'Stars' if bet_type == 'stars' else str(payload.get('coin') or 'TON').upper()
                if coin != 'Stars' and coin not in BASE_CRYPTO_COINS:
                    return self.send_json(400, {'ok': False, 'error': 'Выберите валюту'})
                key, digits = ('stars_balance', 0) if coin == 'Stars' else (BASE_CRYPTO_COINS[coin][0], BASE_CRYPTO_COINS[coin][2])
                amt = parse_amount(payload.get('amount') or 0, decimals=digits)
                if amt <= 0 or (coin == 'Stars' and amt < 10) or state['user'].get(key, 0) < amt:
                    return self.send_json(400, {'ok': False, 'error': 'Проверьте сумму и баланс'})
                state['user'][key] = round(state['user'].get(key, 0) - amt, digits)
                precision = Decimal(1).scaleb(-digits)
                rewards = [{'amount': float((Decimal(str(amt)) * Decimal(str(mult))).quantize(precision, rounding=ROUND_DOWN))}
                           for mult in multipliers]
                for reward in rewards:
                    reward['label'] = f'{reward["amount"]:g} {coin}'
                game.update({'coin': coin, 'balance_key': key, 'digits': digits, 'stake_label': f'{amt:g} {coin}'})
            game['lane_rewards'] = rewards
            save_state(state, game=('cow', game))
            return self.send_json(200, {'ok': True, 'active': True, **cow_view(game), 'state': state_response(state, auth_user)})

        if path in ('/api/cow/step', '/api/cow/cashout'):
            game = db.game_round(uid, 'cow')
            if not game:
                return self.send_json(400, {'ok': False, 'error': 'Начните переход'})
            next_step = path.endswith('/step')
            lane = game['lane']
            if next_step:
                if secrets.randbelow(100) < game['risks'][lane]:
                    state['history'].insert(0, {'time': now, 'action': f'Коровка · полоса {lane + 1}', 'amount': f'-{game["stake_label"]}'})
                    save_state(state, game=('cow', None))
                    return self.send_json(200, {'ok': True, 'active': False, 'hit': True, 'lane': lane + 1, 'state': state_response(state, auth_user)})
                lane += 1
                game['lane'] = lane
                if lane < len(game['risks']):
                    save_state(state, game=('cow', game))
                    return self.send_json(200, {'ok': True, 'active': True, **cow_view(game)})
            if not lane:
                return self.send_json(400, {'ok': False, 'error': 'Сначала пройдите одну полосу'})
            reward = game['lane_rewards'][lane - 1]
            label = _grant_cow_reward(state, game, reward, now)
            save_state(state, game=('cow', None))
            return self.send_json(200, {'ok': True, 'active': False, 'lane': lane, 'reward_label': label, 'state': state_response(state, auth_user)})

        return self.send_json(404, {'ok': False, 'error': 'Unknown endpoint'})


if __name__ == '__main__':
    load_state()
    srv = http.server.ThreadingHTTPServer(('0.0.0.0', PORT), FragmentHandler)
    threading.Thread(target=tick_live_rates, daemon=True).start()
    print(f'Fragment local server running at http://127.0.0.1:{PORT}/')
    srv.serve_forever()
