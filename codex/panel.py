#!/usr/bin/env python3
"""Progress panel for Codex. Runs on your computer only. Python 3.9+, no packages.

  panel.py install     copy the panel and its skill into your home folder
  panel.py open        start the panel if needed and print its address
  panel.py stop        stop it
  panel.py check       see whether everything works (prints counts, no contents)
  panel.py uninstall   remove the panel and its skill
  panel.py demo        show the panel with made-up tasks

What it reads: your Codex task list and task texts, through Codex's own
`codex app-server`, and the end of the matching session files in ~/.codex/sessions.
What it writes: only ~/.codex-progress-panel (your marks, the address key, a log).
It never sends messages to Codex, never answers approvals, and never opens auth.json.
"""
import collections, hmac, http.server, json, os, pathlib, re, secrets, shutil, signal
import subprocess, sys, threading, time, urllib.parse, urllib.request, webbrowser

VERSION = "0.1.0"
PORT = int(os.environ.get("CODEX_PANEL_PORT", "47831"))
HERE = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path(os.environ.get("CODEX_PANEL_HOME") or pathlib.Path.home() / ".codex-progress-panel")
CODEX_HOME = pathlib.Path(os.environ.get("CODEX_HOME") or pathlib.Path.home() / ".codex")
SKILL = pathlib.Path(os.environ.get("CODEX_PANEL_SKILLS") or pathlib.Path.home() / ".agents" / "skills") / "progress-panel"
MARKER = "codex-progress-panel-skill"

DAY = 86400
RECENT = 14 * DAY        # older tasks go to "Earlier" without being read
MAX_THREADS = 500
MAX_DETAILED = 80        # at most this many recent tasks are looked at closely
QUIET = 30 * 60          # an unfinished turn without any activity for this long counts as stopped
WAIT_MAX = 1 * DAY       # an unanswered question or approval is believed for this long
TAIL = 768 * 1024
UUID = re.compile(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")


# ---------- finding and talking to Codex ----------

def find_codex():
    """Prefer the program inside the desktop app, so that both use the same version."""
    env = os.environ.get("CODEX_BIN")
    if env:
        return env if os.path.isfile(env) else None
    found = []
    for root in ("/Applications", str(pathlib.Path.home() / "Applications")):
        for app in ("Codex.app", "ChatGPT.app"):
            found.append(f"{root}/{app}/Contents/Resources/codex")
    for path in found:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return shutil.which("codex")


class CodexError(Exception):
    pass


class Codex:
    """One `codex app-server` child process, spoken to over stdin/stdout. Only read methods are allowed."""
    ALLOWED = {"initialize", "thread/list", "thread/turns/list", "project/list"}

    def __init__(self):
        self.proc, self.n, self.replies = None, 0, {}
        self.cond, self.start_lock, self.used = threading.Condition(), threading.Lock(), 0

    def _start(self):
        exe = find_codex()
        if not exe:
            raise CodexError("no_codex")
        env = dict(os.environ)
        # The panel needs no internet. Point the child at a dead proxy so it can't reach any either.
        for key in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY"):
            env[key] = env[key.lower()] = "http://127.0.0.1:9"
        env["NO_PROXY"] = env["no_proxy"] = ""
        try:
            self.proc = subprocess.Popen([exe, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, env=env, cwd=str(pathlib.Path.home()))
        except OSError:
            raise CodexError("start_failed")
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()
        self._call("initialize", {"clientInfo": {"name": "codex_progress_panel", "title": "Progress panel", "version": VERSION},
                                  "capabilities": {"experimentalApi": True, "requestAttestation": False}})
        self._send({"method": "initialized"})

    def _read(self, proc):
        for line in proc.stdout:
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if "id" in msg and "method" not in msg:
                with self.cond:
                    self.replies[msg["id"]] = msg
                    self.cond.notify_all()
        with self.cond:
            self.cond.notify_all()

    def _send(self, obj):
        with self.cond:
            try:
                self.proc.stdin.write((json.dumps(obj) + "\n").encode())
                self.proc.stdin.flush()
            except (OSError, ValueError):
                raise CodexError("stopped")

    def _call(self, method, params):
        if method not in self.ALLOWED:
            raise CodexError("not_allowed")
        proc = self.proc
        with self.cond:
            self.n += 1
            n = self.n
        self._send({"id": n, "method": method, "params": params})
        with self.cond:
            self.cond.wait_for(lambda: n in self.replies or proc.poll() is not None, 25)
            msg = self.replies.pop(n, None)
        if msg is None:
            raise CodexError("no_answer")
        if "error" in msg:
            raise CodexError("refused: " + str(msg["error"].get("message", ""))[:200])
        return msg["result"]

    def call(self, method, params=None):
        with self.start_lock:
            self.used = time.time()
            if self.proc is None or self.proc.poll() is not None:
                self._start()
        return self._call(method, params or {})

    def close(self, idle=0):
        with self.start_lock:
            if self.proc and self.proc.poll() is None and time.time() - self.used >= idle:
                self.proc.terminate()
                try:
                    self.proc.wait(5)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                self.proc = None


# ---------- working out where a task stands ----------

def read_tail(path):
    """Last part of a session file as parsed lines. Only files inside the Codex folder are opened."""
    if not path:
        return []
    p = pathlib.Path(path).resolve()
    if p.suffix != ".jsonl" or CODEX_HOME.resolve() not in p.parents or not p.is_file():
        return []
    with open(p, "rb") as f:
        size = f.seek(0, 2)
        f.seek(max(0, size - TAIL))
        lines = f.read().split(b"\n")
    if size > TAIL:
        lines = lines[1:]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def scan(lines):
    """Look for a call that is still open, the newest plan, and who reviews approvals."""
    pending, plan, policy, reviewer = collections.OrderedDict(), None, None, "user"
    for entry in lines:
        p = entry.get("payload")
        if not isinstance(p, dict):
            continue
        kind = p.get("type")
        if entry.get("type") == "turn_context":
            policy, reviewer = p.get("approval_policy"), p.get("approvals_reviewer") or "user"
        elif kind in ("task_started", "turn_started"):
            pending.clear()
            plan = None
        elif kind in ("task_complete", "turn_complete", "turn_aborted"):
            pending.clear()
        elif kind in ("function_call", "custom_tool_call"):
            raw = p.get("arguments") or p.get("input") or ""
            try:
                args = json.loads(raw) if isinstance(raw, str) else raw
            except ValueError:
                args = {}
            args = args if isinstance(args, dict) else {}
            if p.get("name") == "update_plan" and isinstance(args.get("plan"), list):
                plan = [{"step": str(s.get("step", "")), "status": s.get("status")} for s in args["plan"] if isinstance(s, dict)]
            pending[p.get("call_id")] = (p.get("name"), args)
        elif kind in ("function_call_output", "custom_tool_call_output"):
            pending.pop(p.get("call_id"), None)
    return {"pending": list(pending.values()), "plan": plan, "policy": policy, "reviewer": reviewer}


def questions_of(args):
    out = []
    for q in args.get("questions") or []:
        if isinstance(q, dict):
            out.append({"text": str(q.get("question", "")),
                        "options": [{"label": str(o.get("label", "")), "about": str(o.get("description", ""))}
                                    for o in q.get("options") or [] if isinstance(o, dict)]})
    return out


def asks(text):
    """True if a message seems to end with a question for the user."""
    text = re.sub(r"```.*?```", "", text or "", flags=re.S)
    lines = [x.strip().rstrip("*_`)）\"”』」 ") for x in text.splitlines() if x.strip()]
    return any(x.endswith(("?", "？")) for x in lines[-3:])


def text_of(item):
    if item.get("type") == "userMessage":
        return "\n".join(c.get("text", "") for c in item.get("content") or [] if c.get("type") == "text")
    return item.get("text") or ""


def classify(turn, info, updated, now):
    """Return (group, why, extra). Groups: answer, review, working, stopped."""
    if turn is None:
        return "stopped", "empty", {}
    says = [i for i in turn.get("items") or [] if i.get("type") == "agentMessage"]
    last = text_of(says[-1]) if says else ""
    status = turn.get("status")
    if status == "completed":
        asked = asks(last) or bool(says and says[-1].get("questions"))
        return ("answer", "asked", {}) if asked else ("review", "finished", {})
    if status == "failed":
        return "stopped", "failed", {"error": str((turn.get("error") or {}).get("message") or "")[:300]}
    if turn.get("completedAt"):
        return "stopped", "interrupted", {}
    # Not finished. From outside the app Codex reports such a turn as interrupted, so look at the session file.
    quiet = now - updated
    if quiet < WAIT_MAX:
        for name, args in info["pending"]:
            if name == "request_user_input":
                return "answer", "choose", {"questions": questions_of(args)}
            if args.get("sandbox_permissions") == "require_escalated" and info["reviewer"] == "user" and info["policy"] != "never":
                return "answer", "approve", {"command": str(args.get("cmd") or args.get("command") or "")[:400],
                                             "reason": str(args.get("justification") or "")[:300]}
    if quiet > QUIET:
        return "stopped", "quiet", {}
    return "working", "running", {}


def basename(path):
    return re.split(r"[\\/]", path.rstrip("\\/"))[-1] or path


class Source:
    """Tasks as the page needs them."""

    def __init__(self):
        self.codex, self.cache, self.lock, self.snap = Codex(), {}, threading.Lock(), (0, None)

    def threads(self):
        out, cursor = [], None
        while len(out) < MAX_THREADS:
            r = self.codex.call("thread/list", {"limit": 100, "sortKey": "updated_at", "cursor": cursor})
            out += r["data"]
            cursor = r.get("nextCursor")
            if not cursor:
                break
        return out

    def projects(self):
        try:
            return {p["id"]: p["name"] for p in self.codex.call("project/list", {"limit": 100})["data"]}
        except CodexError:
            return {}  # older versions don't have projects here

    def place(self, t, names):
        cwd, pid = t.get("cwd") or "", t.get("projectId")
        if pid and pid in names:
            return "p:" + pid, names[pid]
        if "/Documents/Codex/" in cwd.replace("\\", "/"):
            return "none", ""
        name = basename(cwd)
        if "/worktrees/" in cwd.replace("\\", "/"):
            return "w:" + name, name
        return "d:" + cwd, name

    def look(self, t, now):
        stamp = t["updatedAt"]
        try:
            st = os.stat(t["path"])
            key = (t["updatedAt"], st.st_mtime_ns, st.st_size)
            stamp = max(stamp, int(st.st_mtime))
        except (OSError, TypeError):
            key = (t["updatedAt"],)
        hit = self.cache.get(t["id"])
        if not hit or hit[0] != key:
            turns = self.codex.call("thread/turns/list", {"threadId": t["id"], "limit": 1, "itemsView": "summary"})["data"]
            hit = (key, turns[0] if turns else None, scan(read_tail(t.get("path"))))
            self.cache[t["id"]] = hit
        return stamp, hit[1], hit[2]

    def list(self):
        with self.lock:
            now = time.time()
            if self.snap[1] is not None and now - self.snap[0] < 2:
                return self.snap[1]
            threads, names, out = self.threads(), self.projects(), []
            for n, t in enumerate(threads):
                key, name = self.place(t, names)
                item = {"id": t["id"], "title": (t.get("name") or t.get("preview") or "").strip()[:200], "project": key,
                        "projectName": name, "cwd": t.get("cwd") or "", "updated": t["updatedAt"], "group": "earlier", "why": "old", "turn": None}
                if n < MAX_DETAILED and now - t["updatedAt"] < RECENT:
                    try:
                        stamp, turn, info = self.look(t, now)
                        group, why, extra = classify(turn, info, stamp, now)
                        says = [text_of(i) for i in (turn or {}).get("items") or [] if i.get("type") == "agentMessage"]
                        item.update(group=group, why=why, updated=stamp, turn=(turn or {}).get("id"), plan=info["plan"],
                                    last=(says[-1] if says else "")[:600], **extra)
                    except CodexError:
                        item.update(group="stopped", why="unreadable")
                out.append(item)
            # A worktree belongs to the folder with the same name, if there is one.
            home = {i["projectName"]: i["project"] for i in out if i["project"][:2] in ("d:", "p:")}
            for i in out:
                if i["project"].startswith("w:"):
                    i["project"] = home.get(i["projectName"], i["project"])
            self.snap = (time.time(), out)
            return out

    def thread(self, tid, cursor):
        r = self.codex.call("thread/turns/list", {"threadId": tid, "limit": 10, "itemsView": "full", "cursor": cursor, "deferImages": True})
        turns = []
        for t in reversed(r["data"]):
            items, commands, files = [], 0, []
            for i in t.get("items") or []:
                kind = i.get("type")
                if kind in ("userMessage", "agentMessage", "plan"):
                    pics = sum(1 for c in i.get("content") or [] if c.get("type") in ("image", "localImage")) if kind == "userMessage" else 0
                    items.append({"who": "you" if kind == "userMessage" else "codex", "text": text_of(i), "images": pics})
                elif kind == "commandExecution":
                    commands += 1
                elif kind == "fileChange":
                    files += [c.get("path", "") for c in i.get("changes") or []]
            turns.append({"id": t["id"], "at": t.get("startedAt"), "items": items, "commands": commands, "files": list(dict.fromkeys(files))})
        return {"turns": turns, "older": r.get("nextCursor")}


class Demo(Source):
    """Made-up tasks for trying the panel out."""

    def __init__(self, lang):
        self.data = json.loads((HERE / "demo.json").read_text("utf-8"))[lang]
        self.codex = Codex()

    def list(self):
        now = int(time.time())
        return [{**t, "updated": now - t["ago"]} for t in self.data["tasks"]]

    def thread(self, tid, cursor):
        now = int(time.time())
        t = next(t for t in self.data["tasks"] if t["id"] == tid)
        return {"turns": [{**x, "at": now - t["ago"]} for x in self.data["threads"].get(tid, [])], "older": None}


# ---------- your marks ----------

class Marks:
    """"Done" and "later" marks. A mark ends by itself when the task moves on."""

    def __init__(self, path):
        self.path, self.lock = path, threading.Lock()

    def all(self):
        try:
            data = json.loads(self.path.read_text("utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def set(self, tid, mark, turn):
        with self.lock:
            data = self.all()
            if mark:
                data[tid] = {"mark": mark, "turn": turn, "at": int(time.time())}
            else:
                data.pop(tid, None)
            write_private(self.path, json.dumps(data))


def write_private(path, text):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def open_link(url):
    if os.environ.get("CODEX_PANEL_OPEN_LOG"):  # used by the tests
        with open(os.environ["CODEX_PANEL_OPEN_LOG"], "a") as f:
            f.write(url + "\n")
    elif sys.platform == "darwin":
        subprocess.run(["/usr/bin/open", url], check=True, timeout=15)
    elif os.name == "nt":
        os.startfile(url)
    else:
        subprocess.run(["xdg-open", url], check=True, timeout=15)


# ---------- the local page ----------

def make_handler(source, marks, key, port, demo):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def reply(self, code, body, kind="application/json", extra=()):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            for k, v in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"),
                         ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY"),
                         ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                          "connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"), *extra):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def allowed(self):
            """Only this computer, only with the key. The Host check stops other websites from reaching in."""
            if self.headers.get("Host") not in hosts:
                return False
            cookies = dict(c.strip().split("=", 1) for c in (self.headers.get("Cookie") or "").split(";") if "=" in c)
            return hmac.compare_digest(cookies.get(f"panel{port}", "").encode(), key.encode())

        def do_GET(self):
            url = urllib.parse.urlsplit(self.path)
            q = dict(urllib.parse.parse_qsl(url.query))
            if url.path == "/ping":
                return self.reply(200, {"panel": VERSION})
            if url.path == "/" and self.headers.get("Host") in hosts and hmac.compare_digest(q.get("k", "").encode(), key.encode()):
                return self.reply(303, b"", extra=(("Location", "/"), ("Set-Cookie", f"panel{port}={key}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000")))
            if not self.allowed():
                return self.reply(403, "Open the panel from Codex: say “open the progress panel”. 请在 Codex 里说“打开进度面板”。".encode(), "text/plain")
            try:
                if url.path == "/":
                    return self.reply(200, (HERE / "index.html").read_bytes(), "text/html")
                if url.path == "/api/tasks":
                    return self.reply(200, {"tasks": source.list(), "marks": marks.all(), "now": int(time.time()), "demo": demo})
                if url.path == "/api/task" and UUID.match(q.get("id", "")):
                    return self.reply(200, source.thread(q["id"], q.get("cursor")))
            except CodexError as e:
                return self.reply(503, {"error": str(e)})
            except Exception as e:  # keep the page alive and say what broke, without task contents
                return self.reply(500, {"error": "internal: " + type(e).__name__})
            self.reply(404, {"error": "not_found"})

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if size > 10000:
                self.close_connection = True
                return self.reply(413, {"error": "too_big"})
            raw = self.rfile.read(size)
            if not self.allowed() or self.headers.get("X-Panel") != "1" or self.headers.get("Origin") not in {"http://" + h for h in hosts}:
                return self.reply(403, {"error": "forbidden"})
            try:
                body = json.loads(raw)
                tid = str(body.get("id", ""))
            except (ValueError, AttributeError):
                return self.reply(400, {"error": "bad_request"})
            if self.path == "/api/new":
                folder = str(body.get("cwd", ""))
                url = "codex://threads/new" + ("?path=" + urllib.parse.quote(folder, safe="") if os.path.isabs(folder) else "")
            elif not UUID.match(tid):
                return self.reply(400, {"error": "bad_request"})
            elif self.path == "/api/mark" and body.get("mark") in ("done", "later", None):
                marks.set(tid, body["mark"], body.get("turn") if isinstance(body.get("turn"), str) else None)
                return self.reply(200, {"ok": True})
            elif self.path == "/api/open":
                url = "codex://threads/" + tid
            else:
                return self.reply(404, {"error": "not_found"})
            if demo:
                return self.reply(200, {"ok": True, "demo": True})
            try:
                open_link(url)
            except (OSError, subprocess.SubprocessError):
                return self.reply(500, {"error": "open_failed"})
            self.reply(200, {"ok": True})

    return Handler


def get_key():
    path = HOME / "key"
    try:
        key = path.read_text().strip()
        if len(key) >= 32:
            return key
    except OSError:
        pass
    key = secrets.token_urlsafe(32)
    write_private(path, key)
    return key


def serve(demo=None, port=PORT):
    key = get_key()
    source = Demo(demo) if demo else Source()
    marks = Marks(HOME / ("demo-marks.json" if demo else "marks.json"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), make_handler(source, marks, key, port, bool(demo)))
    server.daemon_threads = True
    if not demo:
        write_private(HOME / "pid", str(os.getpid()))

    def tidy():  # let go of Codex when nobody is looking at the panel
        while True:
            time.sleep(30)
            source.codex.close(idle=120)
    threading.Thread(target=tidy, daemon=True).start()
    signal.signal(signal.SIGTERM, lambda *a: threading.Thread(target=server.shutdown, daemon=True).start())
    if demo:
        print(f"http://127.0.0.1:{port}/?k={key}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    source.codex.close()


def ping(port=PORT):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}/ping", timeout=2) as r:
            return json.load(r).get("panel")
    except (OSError, ValueError, AttributeError):
        return None


# ---------- commands ----------

def cmd_open(browser):
    running = ping()
    if running and running != VERSION:
        cmd_stop()
        running = None
    if not running:
        HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
        kw = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
        with open(HOME / "log.txt", "w") as log:
            subprocess.Popen([sys.executable, str(HERE / "panel.py"), "serve"], stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=str(HOME), **kw)
        for _ in range(40):
            if ping():
                break
            time.sleep(0.15)
        else:
            tail = (HOME / "log.txt").read_text(errors="replace").strip().splitlines()[-1:]
            sys.exit("The panel did not start. " + "".join(tail))
    url = f"http://127.0.0.1:{PORT}/?k={get_key()}"
    print(url)
    if browser:
        webbrowser.open(url)


def cmd_stop():
    if not ping():
        print("The panel is not running.")
        return
    try:
        os.kill(int((HOME / "pid").read_text()), signal.SIGTERM)
    except (OSError, ValueError):
        sys.exit("Could not stop the panel.")
    for _ in range(40):
        if not ping():
            print("Stopped.")
            return
        time.sleep(0.15)
    sys.exit("The panel is still running.")


def cmd_check():
    exe, ok = find_codex(), True
    print("python    ", sys.version.split()[0])
    print("codex     ", exe or "NOT FOUND")
    if exe:
        try:
            print("version   ", subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20).stdout.strip())
            s = Source()
            tasks = s.list()
            count = collections.Counter(t["group"] for t in tasks)
            print("tasks     ", len(tasks), dict(count))
            print("unreadable", sum(t["why"] == "unreadable" for t in tasks))
            s.codex.close()
        except (CodexError, OSError, subprocess.SubprocessError) as e:
            ok = False
            print("FAILED    ", e)
    print("skill     ", "saved" if (SKILL / "SKILL.md").is_file() else "not saved")
    print("panel     ", "running" if ping() else "not running")
    sys.exit(0 if exe and ok else 1)


def ours(folder):
    try:
        return MARKER in (folder / "SKILL.md").read_text("utf-8")
    except OSError:
        return False


def cmd_install():
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is needed.")
    app = HOME / "app"
    if SKILL.exists() and not ours(SKILL):
        sys.exit(f"There is already another skill at {SKILL}. Nothing was changed. Ask the user what to do with it.")
    if ping():
        cmd_stop()
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    app.mkdir(exist_ok=True)
    for name in ("panel.py", "index.html", "demo.json"):
        if HERE != app:
            shutil.copyfile(HERE / name, app / name)
    if sys.platform == "darwin":
        start = HOME / "Open progress panel.command"
        start.write_text(f"#!/bin/sh\nexec {sh(sys.executable)} {sh(app / 'panel.py')} open --browser\n", "utf-8")
        start.chmod(0o755)
    template = HERE / "skill" / "SKILL.md"
    if template.is_file():
        SKILL.mkdir(parents=True, exist_ok=True)
        text = template.read_text("utf-8").replace("{{RUN}}", f"{sh(sys.executable)} {sh(app / 'panel.py')}")
        (SKILL / "SKILL.md").write_text(text, "utf-8")
    print("Installed in", HOME)
    print("Skill saved in", SKILL)


def sh(path):
    path = str(path)
    if os.name == "nt":
        return '"' + path + '"'
    return "'" + path.replace("'", "'\\''") + "'"


def cmd_uninstall():
    if ping():
        cmd_stop()
    if ours(SKILL):
        shutil.rmtree(SKILL)
    for name in ("app",):
        shutil.rmtree(HOME / name, ignore_errors=True)
    for name in ("key", "pid", "log.txt", "marks.json", "demo-marks.json", "Open progress panel.command"):
        try:
            (HOME / name).unlink()
        except OSError:
            pass
    try:
        HOME.rmdir()
    except OSError:
        pass
    print("Removed the panel and its skill. Your Codex tasks were not touched.")


def main():
    args = sys.argv[1:] or ["help"]
    cmd = args[0]
    if cmd == "open":
        cmd_open("--browser" in args)
    elif cmd == "serve":
        serve()
    elif cmd == "demo":
        serve("zh" if "zh" in args else "en", PORT + 1)
    elif cmd in ("stop", "check", "install", "uninstall"):
        globals()["cmd_" + cmd]()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
