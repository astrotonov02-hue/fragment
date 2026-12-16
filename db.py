import hashlib
import hmac
import json
import os
import pathlib
import re
import sqlite3
import threading
import uuid

ROOT = pathlib.Path(__file__).resolve().parent
DATA_DIR = pathlib.Path(os.environ['DATA_DIR']) if os.environ.get('DATA_DIR') else (ROOT / 'data')
DB_FILE = DATA_DIR / 'fragment.db'
DB_LOCK = threading.RLock()
DATABASE_URL = os.environ.get('DATABASE_URL', '').strip()
if DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = 'postgresql://' + DATABASE_URL[len('postgres://'):]
USE_PG = bool(DATABASE_URL)

if USE_PG:
    import psycopg


def normalize_phone(value):
    if not isinstance(value, str) or not re.fullmatch(r'\+?[0-9][0-9 ()-]*', value.strip()):
        return None
    digits = re.sub(r'[^0-9]', '', value)
    if re.fullmatch(r'888[0-9]{8}', digits):
        return '+' + digits
    if re.fullmatch(r'7[0-9]{10}', digits) or (not value.strip().startswith('+') and re.fullmatch(r'8[0-9]{10}', digits)):
        return '+7' + digits[1:]
    return None


def owned_phone_numbers(state):
    return {phone for item in state.get('owned_numbers', [])
            if (phone := normalize_phone(item.get('number'))) and phone.startswith('+888')}


def _sqlite_connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_FILE), check_same_thread=False)
    conn.execute('PRAGMA journal_mode=WAL;')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS app_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            payload TEXT NOT NULL,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS tx_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            username TEXT NOT NULL,
            action TEXT NOT NULL,
            amount TEXT NOT NULL
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS account_phones (
            user_id INTEGER PRIMARY KEY REFERENCES users(id),
            base_phone TEXT NOT NULL UNIQUE,
            collectible_phone TEXT UNIQUE
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS user_states (
            user_id INTEGER PRIMARY KEY,
            payload TEXT NOT NULL,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('CREATE TABLE IF NOT EXISTS shared_chats (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS game_rounds (user_id INTEGER NOT NULL, game TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY (user_id, game))')
    conn.execute('CREATE TABLE IF NOT EXISTS music_uploads (id TEXT PRIMARY KEY, user_id INTEGER NOT NULL, mime TEXT NOT NULL, audio BLOB NOT NULL)')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS shared_chat_members (
            user_id INTEGER NOT NULL, chat_id TEXT NOT NULL, PRIMARY KEY (user_id, chat_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS issued_identifiers (
            kind TEXT NOT NULL,
            item_key TEXT NOT NULL,
            user_id INTEGER,
            PRIMARY KEY (kind, item_key)
        )
    ''')
    return conn


_PG_INIT_DONE = False
_PG_CONN = None
_PG_LAST_PING = 0.0
_APP_STATE_CACHE = None
_USER_STATES_CACHE = {}
_REG_USERS_CACHE = None
_SESSION_CACHE = {}
_SHARED_CHATS_CACHE = {}
_SHARED_CHAT_BY_ID = {}
_ISSUED_CACHE = None


def _pg_raw():
    global _PG_CONN, _PG_LAST_PING
    now_ts = time.time()
    if _PG_CONN is not None and not _PG_CONN.closed:
        if now_ts - _PG_LAST_PING < 30.0:
            return _PG_CONN
        try:
            _PG_CONN.execute('SELECT 1')
            _PG_LAST_PING = now_ts
            return _PG_CONN
        except Exception:
            try:
                _PG_CONN.close()
            except Exception:
                pass
            _PG_CONN = None
    dsn = DATABASE_URL
    if 'sslmode=' not in dsn:
        dsn += ('&' if '?' in dsn else '?') + 'sslmode=require'
    _PG_CONN = psycopg.connect(dsn, autocommit=False)
    _PG_LAST_PING = now_ts
    return _PG_CONN


class _PgCtx:
    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type:
            try:
                self.raw.rollback()
            except Exception:
                pass
        else:
            self.raw.commit()

    def execute(self, sql, params=()):
        sql = sql.replace('?', '%s')
        return self.raw.execute(sql, params)

    def executemany(self, sql, seq):
        sql = sql.replace('?', '%s')
        with self.raw.cursor() as cur:
            cur.executemany(sql, seq)
        return cur


def _pg_init(raw):
    global _PG_INIT_DONE
    if _PG_INIT_DONE:
        return
    with _PgCtx(raw) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS app_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                payload TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS tx_log (
                id SERIAL PRIMARY KEY,
                ts TEXT NOT NULL,
                username TEXT NOT NULL,
                action TEXT NOT NULL,
                amount TEXT NOT NULL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS users_username_lower_idx ON users (LOWER(username))')
        conn.execute('CREATE TABLE IF NOT EXISTS game_rounds (user_id INTEGER NOT NULL, game TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY (user_id, game))')
        conn.execute('CREATE TABLE IF NOT EXISTS music_uploads (id TEXT PRIMARY KEY, user_id INTEGER NOT NULL, mime TEXT NOT NULL, audio BYTEA NOT NULL)')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS account_phones (
                user_id INTEGER PRIMARY KEY REFERENCES users(id),
                base_phone TEXT NOT NULL UNIQUE,
                collectible_phone TEXT UNIQUE
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS user_states (
                user_id INTEGER PRIMARY KEY,
                payload TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS shared_chats (
                seq SERIAL,
                id TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS shared_chat_members (
                user_id INTEGER NOT NULL, chat_id TEXT NOT NULL, PRIMARY KEY (user_id, chat_id)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS issued_identifiers (
                kind TEXT NOT NULL,
                item_key TEXT NOT NULL,
                user_id INTEGER,
                PRIMARY KEY (kind, item_key)
            )
        ''')
        cnt = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        if cnt == 0 and DB_FILE.exists():
            sq = sqlite3.connect(str(DB_FILE))
            try:
                for row in sq.execute('SELECT id, payload FROM app_state').fetchall():
                    conn.execute(
                        'INSERT INTO app_state (id, payload) VALUES (?, ?) ON CONFLICT (id) DO NOTHING',
                        row,
                    )
                for row in sq.execute('SELECT id, username, name, password_hash FROM users').fetchall():
                    conn.execute(
                        'INSERT INTO users (id, username, name, password_hash) VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING',
                        row,
                    )
                for row in sq.execute('SELECT user_id, base_phone, collectible_phone FROM account_phones').fetchall():
                    conn.execute(
                        'INSERT INTO account_phones (user_id, base_phone, collectible_phone) VALUES (?, ?, ?) ON CONFLICT DO NOTHING',
                        row,
                    )
                for row in sq.execute('SELECT user_id, payload FROM user_states').fetchall():
                    conn.execute(
                        'INSERT INTO user_states (user_id, payload) VALUES (?, ?) ON CONFLICT (user_id) DO NOTHING',
                        row,
                    )
                for row in sq.execute('SELECT id, payload FROM shared_chats').fetchall():
                    conn.execute(
                        'INSERT INTO shared_chats (id, payload) VALUES (?, ?) ON CONFLICT (id) DO NOTHING',
                        row,
                    )
                for row in sq.execute('SELECT user_id, chat_id FROM shared_chat_members').fetchall():
                    conn.execute(
                        'INSERT INTO shared_chat_members (user_id, chat_id) VALUES (?, ?) ON CONFLICT DO NOTHING',
                        row,
                    )
                for row in sq.execute('SELECT kind, item_key, user_id FROM issued_identifiers').fetchall():
                    conn.execute(
                        'INSERT INTO issued_identifiers (kind, item_key, user_id) VALUES (?, ?, ?) ON CONFLICT DO NOTHING',
                        row,
                    )
                conn.execute("SELECT setval(pg_get_serial_sequence('users', 'id'), COALESCE((SELECT MAX(id) FROM users), 1))")
            finally:
                sq.close()
    _PG_INIT_DONE = True


def _connect():
    if USE_PG:
        raw = _pg_raw()
        _pg_init(raw)
        return _PgCtx(raw)
    return _sqlite_connect()


def hash_password(password):
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 120_000).hex()
    return f'{salt}${dk}'


def verify_password(password, stored):
    try:
        salt, dk_hex = stored.split('$', 1)
        dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 120_000).hex()
        return hmac.compare_digest(dk, dk_hex)
    except Exception:
        return False


def init_db(default_state):
    with DB_LOCK:
        with _connect() as conn:
            row = conn.execute('SELECT payload FROM app_state WHERE id = 1').fetchone()
            if not row:
                conn.execute(
                    'INSERT INTO app_state (id, payload) VALUES (1, ?)',
                    (json.dumps(default_state, ensure_ascii=False),)
                )


def load_state(merge_fn, default_state):
    global _APP_STATE_CACHE
    with DB_LOCK:
        if _APP_STATE_CACHE is None:
            with _connect() as conn:
                row = conn.execute('SELECT payload FROM app_state WHERE id = 1').fetchone()
                if not row:
                    dumped = json.dumps(default_state, ensure_ascii=False)
                    conn.execute('INSERT INTO app_state (id, payload) VALUES (1, ?)', (dumped,))
                    _APP_STATE_CACHE = dumped
                else:
                    _APP_STATE_CACHE = row[0]
        try:
            return merge_fn(json.loads(_APP_STATE_CACHE))
        except Exception:
            return merge_fn(json.loads(json.dumps(default_state)))


def save_state(state):
    global _APP_STATE_CACHE
    dumped = json.dumps(state, ensure_ascii=False)
    with DB_LOCK:
        with _connect() as conn:
            conn.execute(
                'INSERT INTO app_state (id, payload, updated_at) VALUES (1, ?, CURRENT_TIMESTAMP) '
                'ON CONFLICT(id) DO UPDATE SET payload = excluded.payload, updated_at = CURRENT_TIMESTAMP',
                (dumped,)
            )
        _APP_STATE_CACHE = dumped


def load_user_state(user_id, merge_fn, default_state):
    with DB_LOCK:
        cached = _USER_STATES_CACHE.get(user_id)
        if cached is None:
            with _connect() as conn:
                row = conn.execute('SELECT payload FROM user_states WHERE user_id = ?', (user_id,)).fetchone()
                if not row:
                    return merge_fn(json.loads(json.dumps(default_state)))
                cached = row[0]
                _USER_STATES_CACHE[user_id] = cached
        try:
            return merge_fn(json.loads(cached))
        except Exception:
            return merge_fn(json.loads(json.dumps(default_state)))


def game_round(user_id, game):
    with DB_LOCK:
        with _connect() as conn:
            row = conn.execute('SELECT payload FROM game_rounds WHERE user_id = ? AND game = ?', (user_id, game)).fetchone()
            return json.loads(row[0]) if row else None


def music_upload(upload_id):
    with DB_LOCK:
        with _connect() as conn:
            row = conn.execute('SELECT mime, audio FROM music_uploads WHERE id = ?', (upload_id,)).fetchone()
            return (row[0], bytes(row[1])) if row else None


def save_user_state(user_id, state, game=None, music=()):
    save_user_states({user_id: state}, game=(user_id, *game) if game else None,
                     music=((user_id, *change) for change in music))


def save_user_states(states, chat=None, game=None, music=()):
    serialized = [(user_id, json.dumps(state, ensure_ascii=False)) for user_id, state in states.items()]
    with DB_LOCK:
        with _connect() as conn:
            conn.executemany(
                'INSERT INTO user_states (user_id, payload, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) '
                'ON CONFLICT(user_id) DO UPDATE SET payload = excluded.payload, updated_at = CURRENT_TIMESTAMP',
                serialized,
            )
        for user_id, payload_str in serialized:
            _USER_STATES_CACHE[user_id] = payload_str
            for owner, upload_id, mime, data in music:
                if data is None:
                    conn.execute('DELETE FROM music_uploads WHERE id = ? AND user_id = ?', (upload_id, owner))
                else:
                    conn.execute('INSERT INTO music_uploads (id, user_id, mime, audio) VALUES (?, ?, ?, ?)',
                                 (upload_id, owner, mime, data))
            if game is not None:
                owner, name, round_data = game
                if name is None:
                    conn.execute('DELETE FROM game_rounds WHERE user_id = ?', (owner,))
                elif round_data is None:
                    conn.execute('DELETE FROM game_rounds WHERE user_id = ? AND game = ?', (owner, name))
                else:
                    conn.execute('INSERT INTO game_rounds (user_id, game, payload) VALUES (?, ?, ?) '
                                 'ON CONFLICT(user_id, game) DO UPDATE SET payload = excluded.payload',
                                 (owner, name, json.dumps(round_data, ensure_ascii=False)))
            for user_id, state in states.items():
                row = conn.execute('SELECT collectible_phone FROM account_phones WHERE user_id = ?', (user_id,)).fetchone()
                if row and row[0] and row[0] not in owned_phone_numbers(state):
                    conn.execute('UPDATE account_phones SET collectible_phone = NULL WHERE user_id = ?', (user_id,))
            if chat is not None:
                _SHARED_CHAT_BY_ID.pop(chat.get('id'), None)
                _SHARED_CHATS_CACHE.clear()
                conn.execute(
                    'INSERT INTO shared_chats (id, payload) VALUES (?, ?) '
                    'ON CONFLICT(id) DO UPDATE SET payload = excluded.payload',
                    (chat['id'], json.dumps(chat, ensure_ascii=False)),
                )
                sql_m = (
                    'INSERT INTO shared_chat_members (user_id, chat_id) VALUES (?, ?) ON CONFLICT DO NOTHING'
                    if USE_PG else
                    'INSERT OR IGNORE INTO shared_chat_members (user_id, chat_id) VALUES (?, ?)'
                )
                conn.executemany(sql_m, [(user_id, chat['id']) for user_id in chat['member_ids']])


def shared_chats_for(user_id):
    with DB_LOCK:
        cached = _SHARED_CHATS_CACHE.get(user_id)
        if cached is None:
            with _connect() as conn:
                order_col = 'c.seq DESC' if USE_PG else 'c.rowid DESC'
                rows = conn.execute(
                    f'SELECT c.payload FROM shared_chat_members m JOIN shared_chats c ON c.id = m.chat_id '
                    f'WHERE m.user_id = ? ORDER BY {order_col}', (user_id,)
                )
                cached = [payload for payload, in rows]
                _SHARED_CHATS_CACHE[user_id] = cached
        return [json.loads(p) for p in cached]


def get_shared_chat(chat_id):
    with DB_LOCK:
        cached = _SHARED_CHAT_BY_ID.get(chat_id)
        if cached is None:
            with _connect() as conn:
                row = conn.execute('SELECT payload FROM shared_chats WHERE id = ?', (chat_id,)).fetchone()
                if not row:
                    return None
                cached = row[0]
                _SHARED_CHAT_BY_ID[chat_id] = cached
        return json.loads(cached)


def save_shared_chat(chat):
    _SHARED_CHAT_BY_ID.pop(chat.get('id'), None)
    _SHARED_CHATS_CACHE.clear()
    with DB_LOCK:
        with _connect() as conn:
            conn.execute(
                'INSERT INTO shared_chats (id, payload) VALUES (?, ?) '
                'ON CONFLICT(id) DO UPDATE SET payload = excluded.payload',
                (chat['id'], json.dumps(chat, ensure_ascii=False)),
            )
            sql_m = (
                'INSERT INTO shared_chat_members (user_id, chat_id) VALUES (?, ?) ON CONFLICT DO NOTHING'
                if USE_PG else
                'INSERT OR IGNORE INTO shared_chat_members (user_id, chat_id) VALUES (?, ?)'
            )
            conn.executemany(sql_m, [(user_id, chat['id']) for user_id in chat.get('member_ids', [])])


def record_issued_identifiers(entries):
    global _ISSUED_CACHE
    if not entries:
        return
    _ISSUED_CACHE = None
    with DB_LOCK:
        with _connect() as conn:
            sql = (
                'INSERT INTO issued_identifiers (kind, item_key, user_id) VALUES (?, ?, ?) ON CONFLICT DO NOTHING'
                if USE_PG else
                'INSERT OR IGNORE INTO issued_identifiers (kind, item_key, user_id) VALUES (?, ?, ?)'
            )
            conn.executemany(sql, entries)


def all_issued_identifiers():
    global _ISSUED_CACHE
    with DB_LOCK:
        if _ISSUED_CACHE is None:
            res = {'number': set(), 'username': set(), 'gift': set()}
            with _connect() as conn:
                for kind, key in conn.execute('SELECT kind, item_key FROM issued_identifiers'):
                    if kind in res and key:
                        res[kind].add(key)
            _ISSUED_CACHE = res
        return {k: set(v) for k, v in _ISSUED_CACHE.items()}


def registered_users():
    global _REG_USERS_CACHE
    with DB_LOCK:
        if _REG_USERS_CACHE is None:
            with _connect() as conn:
                _REG_USERS_CACHE = {uid: {'id': uid, 'username': username, 'name': name}
                                    for uid, username, name in conn.execute('SELECT id, username, name FROM users')}
        return dict(_REG_USERS_CACHE)


def all_user_states():
    with DB_LOCK:
        with _connect() as conn:
            return {uid: json.loads(payload)
                    for uid, payload in conn.execute('SELECT user_id, payload FROM user_states')}


def phone_settings(user_id):
    with DB_LOCK:
        with _connect() as conn:
            row = conn.execute('SELECT base_phone, collectible_phone FROM account_phones WHERE user_id = ?', (user_id,)).fetchone()
            return {'base': row[0], 'current': row[1] or row[0]} if row else None


def bind_base_phone(user_id, phone):
    with DB_LOCK:
        with _connect() as conn:
            return bool(conn.execute(
                'INSERT INTO account_phones (user_id, base_phone) VALUES (?, ?) ON CONFLICT DO NOTHING',
                (user_id, phone),
            ).rowcount)


def select_login_phone(user_id, phone):
    with DB_LOCK:
        with _connect() as conn:
            if phone is not None and conn.execute(
                'SELECT 1 FROM account_phones WHERE collectible_phone = ? AND user_id != ?',
                (phone, user_id),
            ).fetchone():
                return False
            return bool(conn.execute(
                'UPDATE account_phones SET collectible_phone = ? WHERE user_id = ?',
                (phone, user_id),
            ).rowcount)


def create_user(username, name, password, initial_state, phone):
    global _REG_USERS_CACHE
    _REG_USERS_CACHE = None
    pw_hash = hash_password(password)
    token = uuid.uuid4().hex + uuid.uuid4().hex
    with DB_LOCK:
        with _connect() as conn:
            if conn.execute('SELECT 1 FROM account_phones WHERE base_phone = ?', (phone,)).fetchone():
                return None
            if USE_PG:
                uid = conn.execute(
                    'INSERT INTO users (username, name, password_hash) VALUES (?, ?, ?) RETURNING id',
                    (username, name, pw_hash)
                ).fetchone()[0]
            else:
                cur = conn.execute(
                    'INSERT INTO users (username, name, password_hash) VALUES (?, ?, ?)',
                    (username, name, pw_hash)
                )
                uid = cur.lastrowid
            conn.execute('INSERT INTO account_phones (user_id, base_phone) VALUES (?, ?)', (uid, phone))
            conn.execute(
                'INSERT INTO user_states (user_id, payload) VALUES (?, ?)',
                (uid, json.dumps(initial_state, ensure_ascii=False))
            )
            conn.execute(
                'INSERT INTO sessions (token, user_id) VALUES (?, ?)',
                (token, uid)
            )
            return {'id': uid, 'username': username, 'name': name}, token


def authenticate_user(phone, password, *, legacy_username=None):
    with DB_LOCK:
        with _connect() as conn:
            if legacy_username:
                where_u = 'LOWER(u.username) = LOWER(?)' if USE_PG else 'u.username = ? COLLATE NOCASE'
                row = conn.execute(
                    f'SELECT u.id, u.username, u.name, u.password_hash FROM users u '
                    f'LEFT JOIN account_phones p ON u.id = p.user_id '
                    f'WHERE {where_u} AND p.user_id IS NULL',
                    (legacy_username,),
                ).fetchone()
            else:
                row = conn.execute(
                    'SELECT u.id, u.username, u.name, u.password_hash FROM account_phones p '
                    'JOIN users u ON u.id = p.user_id WHERE p.collectible_phone = ? '
                    'OR (p.collectible_phone IS NULL AND p.base_phone = ?)',
                    (phone, phone),
                ).fetchone()
            if not row or not verify_password(password, row[3]):
                return None
            if legacy_username and not conn.execute(
                'INSERT INTO account_phones (user_id, base_phone) VALUES (?, ?) ON CONFLICT DO NOTHING',
                (row[0], phone),
            ).rowcount:
                return None
            token = uuid.uuid4().hex + uuid.uuid4().hex
            conn.execute('INSERT INTO sessions (token, user_id) VALUES (?, ?)', (token, row[0]))
            return {'id': row[0], 'username': row[1], 'name': row[2]}, token


def get_session_user(token):
    if not token:
        return None
    with DB_LOCK:
        if token in _SESSION_CACHE:
            u = _SESSION_CACHE[token]
            return dict(u) if u else None
        with _connect() as conn:
            row = conn.execute(
                'SELECT u.id, u.username, u.name FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?',
                (token,)
            ).fetchone()
            if not row:
                _SESSION_CACHE[token] = None
                return None
            u = {'id': row[0], 'username': row[1], 'name': row[2]}
            _SESSION_CACHE[token] = u
            return dict(u)


def account_age_seconds(user_id):
    age = ("EXTRACT(EPOCH FROM (LOCALTIMESTAMP - created_at))" if USE_PG
           else "(unixepoch('now') - unixepoch(created_at))")
    with DB_LOCK:
        with _connect() as conn:
            row = conn.execute(f'SELECT {age} FROM users WHERE id = ?', (user_id,)).fetchone()
            return max(0, float(row[0])) if row and row[0] is not None else float('inf')


def delete_session(token):
    if not token:
        return
    _SESSION_CACHE.pop(token, None)
    with DB_LOCK:
        with _connect() as conn:
            conn.execute('DELETE FROM sessions WHERE token = ?', (token,))


def delete_user_sessions(user_id):
    for tk in [k for k, v in list(_SESSION_CACHE.items()) if v and v.get('id') == user_id]:
        _SESSION_CACHE.pop(tk, None)
    with DB_LOCK:
        with _connect() as conn:
            conn.execute('DELETE FROM sessions WHERE user_id = ?', (user_id,))


def all_registered_usernames():
    with DB_LOCK:
        with _connect() as conn:
            rows = conn.execute('SELECT username FROM users').fetchall()
            return {r[0].lower() for r in rows}


def update_user_username(user_id, new_username):
    with DB_LOCK:
        with _connect() as conn:
            conn.execute('UPDATE users SET username = ? WHERE id = ?', (new_username, user_id))


def update_user_password(user_id, new_password):
    pw_hash = hash_password(new_password)
    with DB_LOCK:
        with _connect() as conn:
            conn.execute('UPDATE users SET password_hash = ? WHERE id = ?', (pw_hash, user_id))


def delete_user(user_id):
    global _REG_USERS_CACHE
    for tk in [k for k, v in list(_SESSION_CACHE.items()) if v and v.get('id') == user_id]:
        _SESSION_CACHE.pop(tk, None)
    _SHARED_CHATS_CACHE.clear()
    _SHARED_CHAT_BY_ID.clear()
    _REG_USERS_CACHE = None
    _USER_STATES_CACHE.pop(user_id, None)
    with DB_LOCK:
        with _connect() as conn:
            conn.execute('DELETE FROM sessions WHERE user_id = ?', (user_id,))
            conn.execute('DELETE FROM account_phones WHERE user_id = ?', (user_id,))
            conn.execute('DELETE FROM game_rounds WHERE user_id = ?', (user_id,))
            conn.execute('DELETE FROM music_uploads WHERE user_id = ?', (user_id,))
            conn.execute('DELETE FROM shared_chat_members WHERE user_id = ?', (user_id,))
            conn.execute('DELETE FROM user_states WHERE user_id = ?', (user_id,))
            conn.execute('DELETE FROM users WHERE id = ?', (user_id,))


def log_tx(ts, username, action, amount):
    with DB_LOCK:
        with _connect() as conn:
            conn.execute(
                'INSERT INTO tx_log (ts, username, action, amount) VALUES (?, ?, ?, ?)',
                (ts, username, action, amount)
            )
