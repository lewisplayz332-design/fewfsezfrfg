import os
import sys
import json
import time
import threading
import subprocess
import re
from functools import wraps
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

DATA_DIR = os.environ.get("DATA_DIR", ".")
os.makedirs(DATA_DIR, exist_ok=True)
SCRIPTS_DIR = os.path.abspath(os.path.join(DATA_DIR, "scripts"))
os.makedirs(SCRIPTS_DIR, exist_ok=True)
META_FILE = os.path.join(DATA_DIR, "scripts_meta.json")
KEEPALIVE_URL = os.environ.get("KEEPALIVE_URL", "")
KEEPALIVE_INTERVAL = int(os.environ.get("KEEPALIVE_INTERVAL", "300"))
HOSTER_KEY = "ZEN_HOSTER"

INDEX_HTML = r'''
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ZEN PY HOST</title>
<style>
:root{--bg:#0b0c10;--panel:#15171c;--panel-inner:#1f2228;--border:#2a2e37;--ink:#ffffff;--dim:#8c919c;--accent:#00f5d4;--accent-hover:#34ffdd;--btn-red:#f50057;--btn-red-hover:#ff2b73;--log-bg:#08090b;--log-text:#8c919c}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:'Inter','Segoe UI',-apple-system,sans-serif;padding:28px 40px;min-height:100vh}
h1{font-size:24px;letter-spacing:3px;text-align:center;font-weight:700;margin:10px 0 28px}
.card{background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:20px;margin-bottom:20px;max-width:920px;margin-left:auto;margin-right:auto}
.card-title{font-size:12px;letter-spacing:1.5px;color:var(--ink);font-weight:700;margin-bottom:14px;text-transform:uppercase}
.upload-row{display:flex;gap:12px;align-items:center}
input[type="file"]{display:none}
.file-box{flex:1;background:var(--panel-inner);border:1px solid var(--border);border-radius:4px;padding:10px 14px;color:var(--dim);font-size:12px;cursor:pointer;transition:border-color .15s}
.file-box:hover{border-color:var(--accent)}
.file-box.has-file{color:var(--ink);border-color:var(--accent)}
.btn{background:var(--accent);color:#000;border:none;border-radius:4px;padding:11px 24px;font-size:11px;font-weight:700;letter-spacing:1.5px;cursor:pointer;text-transform:uppercase;transition:background .15s}
.btn:hover{background:var(--accent-hover)}
.btn:disabled{opacity:.4;cursor:not-allowed}
.btn-red{background:var(--btn-red);color:#fff}
.btn-red:hover{background:var(--btn-red-hover)}
.scripts-list{display:flex;flex-direction:column;gap:8px}
.script{background:var(--panel-inner);border:1px solid var(--border);border-left:3px solid var(--accent);border-radius:4px;padding:12px 16px;display:flex;justify-content:space-between;align-items:center}
.script.stopped{border-left-color:var(--btn-red)}
.script-info{display:flex;flex-direction:column;gap:3px}
.script-name{font-size:13px;font-weight:600;color:var(--ink)}
.script-meta{font-size:10px;color:var(--dim);letter-spacing:.5px}
.script-meta .status-running{color:var(--accent);font-weight:700;text-transform:uppercase}
.script-meta .status-stopped{color:var(--btn-red);font-weight:700;text-transform:uppercase}
.script-actions{display:flex;gap:8px}
.empty{text-align:center;color:var(--dim);padding:24px;font-size:12px;letter-spacing:1px}
.terminal-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}
.terminal-header .card-title{margin:0}
select{background:var(--panel-inner);border:1px solid var(--border);color:var(--ink);padding:8px 12px;border-radius:4px;font-family:inherit;font-size:11px;letter-spacing:1px;outline:none;cursor:pointer;min-width:200px}
select:hover{border-color:var(--accent)}
.terminal{background:var(--log-bg);border:1px solid var(--border);border-radius:4px;padding:14px 16px;min-height:320px;max-height:600px;overflow-y:auto;font-family:'Courier New',monospace;font-size:12px;line-height:1.65;color:var(--log-text);white-space:pre-wrap}
.terminal .err{color:var(--btn-red)}
.terminal .ok{color:var(--accent)}
.pip-row{display:flex;gap:12px;align-items:center}
.pip-row input{flex:1;background:var(--panel-inner);border:1px solid var(--border);color:var(--ink);padding:10px 14px;border-radius:4px;font-family:inherit;font-size:12px;outline:none}
.pip-row input:focus{border-color:var(--accent)}
.toast{position:fixed;bottom:24px;right:24px;background:var(--panel);border:1px solid var(--accent);color:var(--ink);padding:12px 20px;border-radius:4px;font-size:12px;letter-spacing:1px;opacity:0;transition:opacity .2s;pointer-events:none;max-width:400px}
.toast.show{opacity:1}
.toast.err{border-color:var(--btn-red);color:var(--btn-red)}
.key-screen{position:fixed;inset:0;background:var(--bg);display:flex;align-items:center;justify-content:center;z-index:999}
.key-card{background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:40px 36px;width:340px;text-align:center}
.key-card h2{font-size:14px;letter-spacing:2px;margin-bottom:20px;color:var(--accent)}
.key-card input{width:100%;background:var(--panel-inner);border:1px solid var(--border);color:var(--ink);padding:11px 14px;border-radius:4px;font-family:inherit;font-size:13px;outline:none;margin-bottom:14px;text-align:center;letter-spacing:2px}
.key-card input:focus{border-color:var(--accent)}
.key-err{color:var(--btn-red);font-size:11px;margin-top:10px;min-height:14px;letter-spacing:1px}
</style>
</head>
<body>

<div class="key-screen" id="key-screen">
  <div class="key-card">
    <h2>🔐 ZEN PY HOST</h2>
    <form id="key-form">
      <input type="password" id="key-input" placeholder="ENTER KEY" autofocus autocomplete="off">
      <button class="btn" type="submit" style="width:100%">UNLOCK</button>
    </form>
    <div class="key-err" id="key-err"></div>
  </div>
</div>

<div id="main" style="display:none">
  <h1>ZEN PY HOST</h1>

  <div class="card">
    <div class="card-title">Upload .py file</div>
    <div class="upload-row">
      <input type="file" id="file-input" accept=".py" onchange="onFileChange(event)">
      <label for="file-input" class="file-box" id="file-box">Choose File · No file chosen</label>
      <button class="btn" id="upload-btn" onclick="uploadFile()" disabled>UPLOAD</button>
    </div>
  </div>

  <div class="card">
    <div class="card-title">Your scripts</div>
    <div class="scripts-list" id="scripts-list">
      <div class="empty" id="empty-state">no scripts uploaded yet</div>
    </div>
  </div>

  <div class="card">
    <div class="terminal-header">
      <div class="card-title">Terminal</div>
      <select id="script-select" onchange="onScriptSelect()">
        <option value="">-- Select a script --</option>
      </select>
    </div>
    <div class="terminal" id="terminal">Select a script above to view output...</div>
  </div>

  <div class="card">
    <div class="card-title">Pip install</div>
    <div class="pip-row">
      <input id="pip-input" placeholder="package name e.g. requests">
      <button class="btn" id="pip-btn" onclick="pipInstall()">INSTALL</button>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
const STORAGE_KEY = 'zen_host_key';
let HOSTER_KEY = localStorage.getItem(STORAGE_KEY) || '';
let ACTIVE_SCRIPT = null;

function toast(msg, err){
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.className = 'toast show' + (err ? ' err' : '');
  setTimeout(() => t.className = 'toast', 2400);
}

async function authedFetch(url, opts){
  opts = opts || {};
  opts.headers = opts.headers || {};
  opts.headers['X-Zen-Key'] = HOSTER_KEY;
  return fetch(url, opts);
}

async function post(url, body){
  const r = await authedFetch(url, {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify(body || {})
  });
  if(r.status === 401){ lockout(); return {ok:false, msg:'unauthorized'}; }
  return r.json();
}

function lockout(){
  localStorage.removeItem(STORAGE_KEY);
  HOSTER_KEY = '';
  location.reload();
}

async function tryAuth(key){
  try{
    const r = await fetch('/api/auth', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({key: key})
    });
    const d = await r.json();
    return d.ok === true;
  }catch(e){ return false; }
}

document.getElementById('key-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const v = document.getElementById('key-input').value.trim();
  const errEl = document.getElementById('key-err');
  if(!v){ errEl.textContent = 'key required'; return; }
  errEl.textContent = 'checking...';
  const ok = await tryAuth(v);
  if(ok){
    HOSTER_KEY = v;
    localStorage.setItem(STORAGE_KEY, v);
    unlockPanel();
  } else {
    errEl.textContent = 'access denied';
    document.getElementById('key-input').value = '';
  }
});

async function unlockPanel(){
  document.getElementById('key-screen').style.display = 'none';
  document.getElementById('main').style.display = 'block';
  await refreshScripts();
  setInterval(pollTerminal, 2500);
  setInterval(refreshScripts, 5000);
}

async function refreshScripts(){
  try{
    const r = await authedFetch('/api/scripts');
    if(r.status === 401) return;
    const scripts = await r.json();
    renderScripts(scripts);
    renderDropdown(scripts);
  }catch(e){}
}

function renderScripts(scripts){
  const list = document.getElementById('scripts-list');
  if(!scripts || scripts.length === 0){
    list.innerHTML = '<div class="empty">no scripts uploaded yet</div>';
    return;
  }
  list.innerHTML = scripts.map(s => {
    const statusClass = s.running ? 'status-running' : 'status-stopped';
    const statusText = s.running ? 'RUNNING' : 'STOPPED';
    const cardClass = s.running ? '' : 'stopped';
    const actionBtn = s.running
      ? '<button class="btn btn-red" onclick="stopScript(\'' + s.id + '\')">STOP</button>'
      : '<button class="btn" onclick="startScript(\'' + s.id + '\')">START</button>';
    return '<div class="script ' + cardClass + '">' +
      '<div class="script-info">' +
        '<div class="script-name">' + s.name + '</div>' +
        '<div class="script-meta">' + s.size + ' bytes · <span class="' + statusClass + '">' + statusText + '</span></div>' +
      '</div>' +
      '<div class="script-actions">' + actionBtn +
        '<button class="btn btn-red" onclick="deleteScript(\'' + s.id + '\')">DELETE</button>' +
      '</div>' +
    '</div>';
  }).join('');
}

function renderDropdown(scripts){
  const sel = document.getElementById('script-select');
  const current = sel.value;
  let html = '<option value="">-- Select a script --</option>';
  if(scripts){
    html += scripts.map(s => '<option value="' + s.id + '">' + s.name + '</option>').join('');
  }
  sel.innerHTML = html;
  if(current && scripts && scripts.some(s => s.id === current)) sel.value = current;
}

function onFileChange(ev){
  const f = ev.target.files[0];
  const box = document.getElementById('file-box');
  const btn = document.getElementById('upload-btn');
  if(f){
    box.textContent = f.name + ' · ' + Math.round(f.size/1024) + 'KB';
    box.classList.add('has-file');
    btn.disabled = false;
  } else {
    box.textContent = 'Choose File · No file chosen';
    box.classList.remove('has-file');
    btn.disabled = true;
  }
}

async function uploadFile(){
  const f = document.getElementById('file-input').files[0];
  if(!f){ toast('no file selected', true); return; }
  if(!f.name.endsWith('.py')){ toast('must be .py file', true); return; }
  const fd = new FormData();
  fd.append('file', f);
  const btn = document.getElementById('upload-btn');
  btn.disabled = true;
  toast('uploading ' + f.name + '...');
  try{
    const r = await fetch('/api/upload', {
      method: 'POST',
      headers: {'X-Zen-Key': HOSTER_KEY},
      body: fd
    });
    if(r.status === 401){ lockout(); return; }
    const d = await r.json();
    if(d.ok){
      toast('uploaded · auto-started');
      document.getElementById('file-input').value = '';
      document.getElementById('file-box').textContent = 'Choose File · No file chosen';
      document.getElementById('file-box').classList.remove('has-file');
      await refreshScripts();
    } else {
      toast(d.msg || 'upload failed', true);
      btn.disabled = false;
    }
  }catch(e){
    toast('upload error', true);
    btn.disabled = false;
  }
}

async function startScript(id){
  toast('starting...');
  const r = await post('/api/start', {id: id});
  toast(r.ok ? 'started' : (r.msg || 'failed'), !r.ok);
  await refreshScripts();
}

async function stopScript(id){
  const r = await post('/api/stop', {id: id});
  toast(r.ok ? 'stopped' : (r.msg || 'failed'), !r.ok);
  await refreshScripts();
}

async function deleteScript(id){
  if(!confirm('delete this script?')) return;
  const r = await post('/api/delete', {id: id});
  toast(r.ok ? 'deleted' : 'failed', !r.ok);
  if(ACTIVE_SCRIPT === id){
    ACTIVE_SCRIPT = null;
    document.getElementById('terminal').textContent = 'Select a script above to view output...';
  }
  await refreshScripts();
}

function onScriptSelect(){
  const sel = document.getElementById('script-select');
  ACTIVE_SCRIPT = sel.value || null;
  const term = document.getElementById('terminal');
  if(ACTIVE_SCRIPT){
    term.textContent = 'loading...';
    pollTerminal();
  } else {
    term.textContent = 'Select a script above to view output...';
  }
}

async function pollTerminal(){
  if(!ACTIVE_SCRIPT) return;
  try{
    const r = await authedFetch('/api/logs/' + ACTIVE_SCRIPT);
    if(r.status === 401) return;
    const d = await r.json();
    const lines = d.lines || [];
    const term = document.getElementById('terminal');
    term.innerHTML = lines.map(l => {
      const cls = (l.includes('[!]') || l.includes('Error') || l.includes('Traceback') || l.includes('Exception')) ? 'err'
                : (l.includes('[+]') || l.includes('[OK]') || l.includes('[START]') || l.includes('Successfully')) ? 'ok' : '';
      return '<div class="' + cls + '">' + l.replace(/</g,'&lt;') + '</div>';
    }).join('');
    term.scrollTop = term.scrollHeight;
  }catch(e){}
}

async function pipInstall(){
  const pkg = document.getElementById('pip-input').value.trim();
  if(!pkg){ toast('package empty', true); return; }
  const btn = document.getElementById('pip-btn');
  btn.disabled = true;
  toast('installing ' + pkg + '...');
  try{
    const r = await post('/api/pip_install', {package: pkg});
    if(r.ok){
      toast('installed · ' + pkg);
      document.getElementById('pip-input').value = '';
    } else {
      toast('failed · ' + (r.msg || 'check server logs'), true);
    }
  }catch(e){
    toast('install error', true);
  }
  btn.disabled = false;
}

document.getElementById('pip-input').addEventListener('keydown', (e) => {
  if(e.key === 'Enter'){ e.preventDefault(); pipInstall(); }
});

(async () => {
  if(HOSTER_KEY){
    const ok = await tryAuth(HOSTER_KEY);
    if(ok) unlockPanel();
    else { localStorage.removeItem(STORAGE_KEY); HOSTER_KEY = ''; }
  }
})();
</script>

</body>
</html>
'''

PROCS = {}
LOGS = {}
LOG_LOCK = threading.Lock()
META = {}
META_LOCK = threading.Lock()

def _append_log(sid, line):
    with LOG_LOCK:
        LOGS.setdefault(sid, []).append(line)
        if len(LOGS[sid]) > 1000:
            LOGS[sid] = LOGS[sid][-1000:]

def _reader(sid, proc):
    try:
        for raw in iter(proc.stdout.readline, b""):
            try:
                line = raw.decode("utf-8", "ignore").rstrip()
            except Exception:
                line = str(raw)
            if line:
                _append_log(sid, line)
    except Exception as e:
        _append_log(sid, f"[!] reader died: {e}")
    _append_log(sid, "[EXIT] process ended")

def _load_meta():
    global META
    if os.path.exists(META_FILE):
        try:
            with open(META_FILE) as f:
                META = json.load(f)
        except Exception:
            META = {}

def _save_meta():
    try:
        tmp = META_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(META, f, indent=2)
        os.replace(tmp, META_FILE)
    except Exception: pass

_load_meta()

def _list_scripts():
    out = []
    if not os.path.isdir(SCRIPTS_DIR):
        return out
    for fname in sorted(os.listdir(SCRIPTS_DIR)):
        if not fname.endswith(".py"): continue
        sid = fname[:-3]
        fpath = os.path.join(SCRIPTS_DIR, fname)
        try: size = os.path.getsize(fpath)
        except Exception: size = 0
        proc = PROCS.get(sid)
        running = proc is not None and proc.poll() is None
        out.append({"id": sid, "name": fname, "size": size, "running": running})
    return out

def _spawn(sid):
    fname = sid + ".py"
    fpath = os.path.join(SCRIPTS_DIR, fname)
    if not os.path.exists(fpath):
        return False, f"file not found: {fpath}"
    proc = PROCS.get(sid)
    if proc and proc.poll() is None:
        return False, "already running"
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    try:
        new_proc = subprocess.Popen(
            [sys.executable, "-u", fname],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env,
            bufsize=0,
            cwd=SCRIPTS_DIR,
        )
    except Exception as e:
        return False, str(e)
    PROCS[sid] = new_proc
    LOGS[sid] = []
    _append_log(sid, f"[START] {fname} · pid {new_proc.pid}")
    threading.Thread(target=_reader, args=(sid, new_proc), daemon=True).start()
    return True, "started"

def _stop(sid):
    proc = PROCS.get(sid)
    if not proc or proc.poll() is not None:
        return False, "not running"
    try:
        proc.terminate()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.kill()
    except Exception: pass
    return True, "stopped"

def _delete(sid):
    _stop(sid)
    fpath = os.path.join(SCRIPTS_DIR, sid + ".py")
    try:
        if os.path.exists(fpath): os.remove(fpath)
    except Exception: pass
    PROCS.pop(sid, None)
    LOGS.pop(sid, None)
    return True, "deleted"

def _keepalive():
    if not KEEPALIVE_URL:
        return
    import requests
    while True:
        try:
            requests.get(KEEPALIVE_URL, timeout=10)
            print(f"[KEEPALIVE] pinged {KEEPALIVE_URL}")
        except Exception as e:
            print(f"[KEEPALIVE] failed: {e}")
        time.sleep(KEEPALIVE_INTERVAL)

threading.Thread(target=_keepalive, daemon=True).start()

def _auto_restart():
    time.sleep(2)
    with META_LOCK:
        autostart = [sid for sid, m in META.items() if m.get("autostart")]
    for sid in autostart:
        if os.path.exists(os.path.join(SCRIPTS_DIR, sid + ".py")):
            _spawn(sid)
            time.sleep(1)

threading.Thread(target=_auto_restart, daemon=True).start()

def key_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        supplied = request.headers.get("X-Zen-Key", "").strip()
        if supplied != HOSTER_KEY:
            return jsonify({"ok": False, "msg": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper

@app.route("/")
def panel():
    return render_template_string(INDEX_HTML)

@app.route("/api/auth", methods=["POST"])
def api_auth():
    data = request.get_json() or {}
    if str(data.get("key", "")).strip() == HOSTER_KEY:
        return jsonify({"ok": True})
    return jsonify({"ok": False}), 401

@app.route("/health")
def health():
    return jsonify({"ok": True, "ts": int(time.time()),
                    "scripts": len(_list_scripts()),
                    "running": sum(1 for p in PROCS.values() if p.poll() is None)})

@app.route("/api/upload", methods=["POST"])
@key_required
def api_upload():
    if "file" not in request.files:
        return jsonify({"ok": False, "msg": "no file"})
    f = request.files["file"]
    if not f.filename or not f.filename.endswith(".py"):
        return jsonify({"ok": False, "msg": "must be .py"})
    safe = "".join(c for c in f.filename if c.isalnum() or c in "._- ")
    if not safe.endswith(".py"):
        safe += ".py"
    sid = safe[:-3]
    fpath = os.path.join(SCRIPTS_DIR, safe)
    try:
        f.save(fpath)
    except Exception as e:
        return jsonify({"ok": False, "msg": f"save failed: {e}"})
    _stop(sid)
    ok, msg = _spawn(sid)
    with META_LOCK:
        META[sid] = {"autostart": True, "uploaded": int(time.time())}
        _save_meta()
    return jsonify({"ok": ok, "id": sid, "name": safe, "msg": msg})

@app.route("/api/start", methods=["POST"])
@key_required
def api_start():
    data = request.get_json() or {}
    sid = str(data.get("id", ""))
    ok, msg = _spawn(sid)
    if ok:
        with META_LOCK:
            META.setdefault(sid, {})["autostart"] = True
            _save_meta()
    return jsonify({"ok": ok, "msg": msg})

@app.route("/api/stop", methods=["POST"])
@key_required
def api_stop():
    data = request.get_json() or {}
    sid = str(data.get("id", ""))
    ok, msg = _stop(sid)
    if ok:
        with META_LOCK:
            META.setdefault(sid, {})["autostart"] = False
            _save_meta()
    return jsonify({"ok": ok, "msg": msg})

@app.route("/api/delete", methods=["POST"])
@key_required
def api_delete():
    data = request.get_json() or {}
    sid = str(data.get("id", ""))
    ok, msg = _delete(sid)
    with META_LOCK:
        META.pop(sid, None)
        _save_meta()
    return jsonify({"ok": ok, "msg": msg})

@app.route("/api/scripts")
@key_required
def api_scripts():
    return jsonify(_list_scripts())

@app.route("/api/logs/<sid>")
@key_required
def api_logs(sid):
    with LOG_LOCK:
        return jsonify({"lines": LOGS.get(sid, [])})

@app.route("/api/pip_install", methods=["POST"])
@key_required
def api_pip_install():
    data = request.get_json() or {}
    pkg = str(data.get("package", "")).strip()
    if not pkg:
        return jsonify({"ok": False, "msg": "package empty"})
    if not re.match(r"^[A-Za-z0-9._\-\[\]>=<]+$", pkg):
        return jsonify({"ok": False, "msg": "invalid package name"})
    try:
        r = subprocess.run([sys.executable, "-m", "pip", "install", pkg],
                           capture_output=True, text=True, timeout=180)
        out = (r.stdout or "")[-2000:] + (r.stderr or "")[-2000:]
        return jsonify({"ok": r.returncode == 0, "output": out})
    except subprocess.TimeoutExpired:
        return jsonify({"ok": False, "msg": "pip timed out (180s)"})
    except Exception as e:
        return jsonify({"ok": False, "msg": str(e)})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, threaded=True)
