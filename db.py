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


def _connect():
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
    with DB_LOCK:
        init_db(default_state)
        with _connect() as conn:
            row = conn.execute('SELECT payload FROM app_state WHERE id = 1').fetchone()
            if not row:
                return merge_fn(json.loads(json.dumps(default_state)))
            try:
                return merge_fn(json.loads(row[0]))
            except Exception:
                return merge_fn(json.loads(json.dumps(default_state)))


def save_state(state):
    with DB_LOCK:
        with _connect() as conn:
            conn.execute(
                'INSERT INTO app_state (id, payload, updated_at) VALUES (1, ?, CURRENT_TIMESTAMP) '
                'ON CONFLICT(id) DO UPDATE SET payload = excluded.payload, updated_at = CURRENT_TIMESTAMP',
                (json.dumps(state, ensure_ascii=False),)
            )


def load_user_state(user_id, merge_fn, default_state):
    with DB_LOCK:
        with _connect() as conn:
            row = conn.execute('SELECT payload FROM user_states WHERE user_id = ?', (user_id,)).fetchone()
            if not row:
                return merge_fn(json.loads(json.dumps(default_state)))
            try:
                return merge_fn(json.loads(row[0]))
            except Exception:
                return merge_fn(json.loads(json.dumps(default_state)))


def save_user_state(user_id, state):
    save_user_states({user_id: state})


def save_user_states(states, chat=None):
    with DB_LOCK:
        with _connect() as conn:
            conn.executemany(
                'INSERT INTO user_states (user_id, payload, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) '
                'ON CONFLICT(user_id) DO UPDATE SET payload = excluded.payload, updated_at = CURRENT_TIMESTAMP',
                [(user_id, json.dumps(state, ensure_ascii=False)) for user_id, state in states.items()],
            )
            for user_id, state in states.items():
                row = conn.execute('SELECT collectible_phone FROM account_phones WHERE user_id = ?', (user_id,)).fetchone()
                if row and row[0] and row[0] not in owned_phone_numbers(state):
                    conn.execute('UPDATE account_phones SET collectible_phone = NULL WHERE user_id = ?', (user_id,))
            if chat is not None:
                conn.execute(
                    'INSERT INTO shared_chats (id, payload) VALUES (?, ?) '
                    'ON CONFLICT(id) DO UPDATE SET payload = excluded.payload',
                    (chat['id'], json.dumps(chat, ensure_ascii=False)),
                )
                conn.executemany(
                    'INSERT OR IGNORE INTO shared_chat_members (user_id, chat_id) VALUES (?, ?)',
                    [(user_id, chat['id']) for user_id in chat['member_ids']],
                )


def shared_chats_for(user_id):
    with DB_LOCK:
        with _connect() as conn:
            rows = conn.execute(
                'SELECT c.payload FROM shared_chat_members m JOIN shared_chats c ON c.id = m.chat_id '
                'WHERE m.user_id = ? ORDER BY c.rowid DESC', (user_id,)
            )
            return [json.loads(payload) for payload, in rows]


def get_shared_chat(chat_id):
    with DB_LOCK:
        with _connect() as conn:
            row = conn.execute('SELECT payload FROM shared_chats WHERE id = ?', (chat_id,)).fetchone()
            return json.loads(row[0]) if row else None


def save_shared_chat(chat):
    with DB_LOCK:
        with _connect() as conn:
            conn.execute(
                'INSERT INTO shared_chats (id, payload) VALUES (?, ?) '
                'ON CONFLICT(id) DO UPDATE SET payload = excluded.payload',
                (chat['id'], json.dumps(chat, ensure_ascii=False)),
            )
            conn.executemany(
                'INSERT OR IGNORE INTO shared_chat_members (user_id, chat_id) VALUES (?, ?)',
                [(user_id, chat['id']) for user_id in chat.get('member_ids', [])],
            )


def record_issued_identifiers(entries):
    if not entries:
        return
    with DB_LOCK:
        with _connect() as conn:
            conn.executemany(
                'INSERT OR IGNORE INTO issued_identifiers (kind, item_key, user_id) VALUES (?, ?, ?)',
                entries,
            )


def all_issued_identifiers():
    res = {'number': set(), 'username': set(), 'gift': set()}
    with DB_LOCK:
        with _connect() as conn:
            for kind, key in conn.execute('SELECT kind, item_key FROM issued_identifiers'):
                if kind in res and key:
                    res[kind].add(key)
    return res


def registered_users():
    with DB_LOCK:
        with _connect() as conn:
            return {uid: {'id': uid, 'username': username, 'name': name}
                    for uid, username, name in conn.execute('SELECT id, username, name FROM users')}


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
            return bool(conn.execute(
                'UPDATE OR IGNORE account_phones SET collectible_phone = ? WHERE user_id = ?',
                (phone, user_id),
            ).rowcount)


def create_user(username, name, password, initial_state, phone):
    pw_hash = hash_password(password)
    token = uuid.uuid4().hex + uuid.uuid4().hex
    with DB_LOCK:
        with _connect() as conn:
            if conn.execute('SELECT 1 FROM account_phones WHERE base_phone = ?', (phone,)).fetchone():
                return None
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
                row = conn.execute(
                    'SELECT u.id, u.username, u.name, u.password_hash FROM users u '
                    'LEFT JOIN account_phones p ON u.id = p.user_id '
                    'WHERE u.username = ? COLLATE NOCASE AND p.user_id IS NULL',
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
        with _connect() as conn:
            row = conn.execute(
                'SELECT u.id, u.username, u.name FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?',
                (token,)
            ).fetchone()
            if not row:
                return None
            return {'id': row[0], 'username': row[1], 'name': row[2]}


def delete_session(token):
    if not token:
        return
    with DB_LOCK:
        with _connect() as conn:
            conn.execute('DELETE FROM sessions WHERE token = ?', (token,))


def all_registered_usernames():
    with DB_LOCK:
        with _connect() as conn:
            rows = conn.execute('SELECT username FROM users').fetchall()
            return {r[0].lower() for r in rows}


def update_user_username(user_id, new_username):
    with DB_LOCK:
        with _connect() as conn:
            conn.execute('UPDATE users SET username = ? WHERE id = ?', (new_username, user_id))


def log_tx(ts, username, action, amount):
    with DB_LOCK:
        with _connect() as conn:
            conn.execute(
                'INSERT INTO tx_log (ts, username, action, amount) VALUES (?, ?, ?, ?)',
                (ts, username, action, amount)
            )
