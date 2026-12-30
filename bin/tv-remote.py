#!/usr/bin/env python3
import json, os, socket, subprocess, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ["DISPLAY"] = ":0"

HOME = os.path.expanduser("~")
CONFIG_PATH = os.path.join(HOME, ".config", "tvbox", "config.json")
HOME_HTML = f"file://{HOME}/.local/share/tv-home.html"

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    CFG = json.load(f)

TOKEN = CFG.get("token", "mysecret777")
PORT = int(CFG.get("port", 8000))
INPUT_LOCK = threading.Lock()

def notify(title, text=""):
    subprocess.Popen(["notify-send", "-t", "2500", title, text])

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def is_mpv_running():
    return subprocess.run(["pgrep", "-x", "mpv"], stdout=subprocess.DEVNULL).returncode == 0

def focus_chromium():
    subprocess.run(["xdotool", "search", "--onlyvisible", "--class", "chromium", "windowactivate"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def action_back():
    if is_mpv_running():
        subprocess.run(["pkill", "-x", "mpv"])
        focus_chromium()
        notify("📺 Возврат в меню")
    else:
        focus_chromium()
        subprocess.Popen(["xdotool", "key", "XF86Back"])

def action_home():
    subprocess.run(["pkill", "-x", "mpv"], stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-f", "chromium"], stderr=subprocess.DEVNULL)
    notify("🏠 Главный экран")

def play_stream(url, title="ТВ-канал"):
    subprocess.run(["pkill", "-x", "mpv"], stderr=subprocess.DEVNULL)
    notify("📺 Включаю канал", title)
    subprocess.Popen([
        "mpv", "--fs", "--ontop", "--no-border", "--force-window=immediate",
        "--geometry=100%:100%", "--autofit=100%x100%",
        "--video-sync=display-resample", "--cache=yes",
        "--demuxer-max-bytes=80M", "--hls-bitrate=max",
        "--ytdl-format=bestvideo[height<=720][fps<=30]+bestaudio/best[height<=720]",
        url
    ])

ALLOWED_CMDS = {
    "lclick": lambda: subprocess.Popen(["xdotool", "click", "1"]),
    "rclick": lambda: subprocess.Popen(["xdotool", "click", "3"]),
    "up": lambda: subprocess.Popen(["xdotool", "click", "4"]),
    "down": lambda: subprocess.Popen(["xdotool", "click", "5"]),
    "sleft": lambda: subprocess.Popen(["xdotool", "click", "6"]),
    "sright": lambda: subprocess.Popen(["xdotool", "click", "7"]),
    "left": lambda: subprocess.Popen(["xdotool", "key", "Left"]),
    "key_up": lambda: subprocess.Popen(["xdotool", "key", "Up"]),
    "key_down": lambda: subprocess.Popen(["xdotool", "key", "Down"]),
    "right": lambda: subprocess.Popen(["xdotool", "key", "Right"]),
    "space": lambda: subprocess.Popen(["xdotool", "key", "space"]),
    "back": action_back,
    "home": action_home,
    "bs": lambda: subprocess.Popen(["xdotool", "key", "BackSpace"]),
    "clear": lambda: subprocess.Popen(["xdotool", "key", "ctrl+a", "BackSpace"]),
    "enter": lambda: subprocess.Popen(["xdotool", "key", "Return"]),
    "zin": lambda: subprocess.Popen(["xdotool", "key", "ctrl+plus"]),
    "zout": lambda: subprocess.Popen(["xdotool", "key", "ctrl+minus"]),
    "zreset": lambda: subprocess.Popen(["xdotool", "key", "ctrl+0"]),
    "mpv": lambda: subprocess.Popen([os.path.join(HOME, ".local", "bin", "play-mpv")]),
}

HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>TV Пульт</title>
<style>
body{background:#0d1117;color:#fff;font-family:sans-serif;margin:0;padding:10px;display:flex;flex-direction:column;height:97vh;box-sizing:border-box}
#pad{flex:1;background:#161b22;border:2px solid #30363d;border-radius:16px;touch-action:none;display:flex;align-items:center;justify-content:center;color:#8b949e;font-size:15px;margin-bottom:10px;user-select:none;text-align:center;padding:12px}
.row{display:flex;gap:8px;margin-bottom:8px}
button{flex:1;padding:15px 6px;font-size:16px;background:#21262d;color:#fff;border:1px solid #30363d;border-radius:12px}
button:active{background:#388bfd}
.home-btn{background:#1f6feb;font-weight:bold;border:none}
.go-btn{background:#238636;font-weight:bold;border:none;flex:0.75}
input{flex:3;padding:14px;font-size:17px;border-radius:12px;border:2px solid #30363d;background:#161b22;color:#fff;outline:none}
input:focus{border-color:#58a6ff}
</style></head><body>
<div class="row">
  <input id="txt" type="text" enterkeyhint="search" placeholder="Печатайте (сразу идёт на ТВ)..." autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false">
  <button type="button" onclick="clearAll()" style="flex:0.45">⌫</button>
  <button type="button" class="go-btn" onclick="pressEnter()">Найти</button>
</div>
<div id="pad">Тачпад:<br>1 палец — курсор и клик<br>2 пальца — прокрутка и ПКМ<br>Щипок — масштаб страницы</div>
<div class="row">
  <button class="home-btn" onclick="cmd('home')">🏠 Домой</button>
  <button onclick="cmd('back')">⬅ Назад</button>
  <button onclick="cmd('zout')">🔍−</button>
  <button onclick="cmd('zreset')">100%</button>
  <button onclick="cmd('zin')">🔍+</button>
</div>
<div class="row">
  <button onclick="cmd('left')">⏪</button>
  <button onclick="cmd('space')">⏯ Пауза</button>
  <button onclick="cmd('right')">⏩</button>
  <button onclick="cmd('key_up')">🔼 Вверх</button>
  <button onclick="cmd('key_down')">🔽 Вниз</button>
</div>
<script>
const T = new URLSearchParams(location.search).get('t') || '';
let lx=0, ly=0, lastDist=0, moved=false, maxFingers=0, scrollX=0, scrollY=0, pinchAcc=0, prev='';
let sendTimer=null, queue=Promise.resolve();
const pad=document.getElementById('pad');
const inp=document.getElementById('txt');

function enqueue(url){
  queue = queue.then(()=>fetch(url)).catch(()=>{});
}

inp.addEventListener('input', ()=>{
  clearTimeout(sendTimer);
  sendTimer = setTimeout(()=>{
    const cur = inp.value;
    if (cur.length > prev.length && cur.startsWith(prev)) {
      enqueue('/t?t='+T+'&q='+encodeURIComponent(cur.slice(prev.length)));
    } else if (cur.length < prev.length && prev.startsWith(cur)) {
      const diff = prev.length - cur.length;
      enqueue('/bs?t='+T+'&n='+diff);
    } else {
      enqueue('/c?t='+T+'&q=clear');
      if(cur) enqueue('/t?t='+T+'&q='+encodeURIComponent(cur));
    }
    prev = cur;
  }, 90);
});

inp.addEventListener('keydown', e=>{
  if(e.key === 'Enter'){ e.preventDefault(); pressEnter(); }
  else if(e.key === 'Backspace' && inp.value === ''){ enqueue('/c?t='+T+'&q=bs'); }
});

function clearAll(){ clearTimeout(sendTimer); inp.value=''; prev=''; enqueue('/c?t='+T+'&q=clear'); }
function pressEnter(){
  clearTimeout(sendTimer);
  const cur = inp.value;
  if(cur !== prev && cur.startsWith(prev)){
    enqueue('/t?t='+T+'&q='+encodeURIComponent(cur.slice(prev.length)));
  }
  enqueue('/c?t='+T+'&q=enter');
  inp.value=''; prev=''; inp.blur();
}

function getCenter(t){
  if(t.length === 1) return {x: t[0].clientX, y: t[0].clientY};
  return { x: (t[0].clientX + t[1].clientX) / 2, y: (t[0].clientY + t[1].clientY) / 2 };
}

function getDist(t){
  if(t.length < 2) return 0;
  return Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
}

pad.addEventListener('touchstart', e=>{
  e.preventDefault();
  maxFingers = Math.max(maxFingers, e.touches.length);
  const c = getCenter(e.touches);
  lx = c.x; ly = c.y;
  if(e.touches.length === 1){ moved = false; scrollX = 0; scrollY = 0; pinchAcc = 0; }
  else if(e.touches.length >= 2){ lastDist = getDist(e.touches); pinchAcc = 0; }
});

pad.addEventListener('touchmove', e=>{
  e.preventDefault();
  const c = getCenter(e.touches);
  const dx = c.x - lx;
  const dy = c.y - ly;
  lx = c.x; ly = c.y;

  if(e.touches.length >= 2){
    const dist = getDist(e.touches);
    pinchAcc += (dist - lastDist);
    lastDist = dist;
    if(Math.abs(pinchAcc) >= 45){
      moved = true;
      cmd(pinchAcc > 0 ? 'zin' : 'zout');
      pinchAcc = 0; scrollY = 0; scrollX = 0;
      return;
    }
    scrollY += dy; scrollX += dx;
    const step = 16;
    while(Math.abs(scrollY) >= step){
      moved = true;
      cmd(scrollY > 0 ? 'up' : 'down');
      scrollY += (scrollY > 0 ? -step : step);
    }
    while(Math.abs(scrollX) >= step){
      moved = true;
      cmd(scrollX > 0 ? 'sleft' : 'sright');
      scrollX += (scrollX > 0 ? -step : step);
    }
  } else if(maxFingers === 1){
    const mx = Math.round(dx * 1.8);
    const my = Math.round(dy * 1.8);
    if(Math.abs(mx) > 0 || Math.abs(my) > 0){
      moved = true;
      fetch('/m?t='+T+'&dx='+mx+'&dy='+my);
    }
  }
});

pad.addEventListener('touchend', e=>{
  e.preventDefault();
  if(e.touches.length > 0){
    const c = getCenter(e.touches);
    lx = c.x; ly = c.y;
    if(e.touches.length >= 2) lastDist = getDist(e.touches);
    return;
  }
  if(!moved) cmd(maxFingers >= 2 ? 'rclick' : 'lclick');
  maxFingers = 0;
});

function cmd(c){enqueue('/c?t='+T+'&q='+c)}
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)

        if u.path == "/info":
            ip = get_local_ip()
            remote_url = f"http://{ip}:{PORT}/?t={TOKEN}"
            data = json.dumps({"url": remote_url, "channels": CFG.get("channels", [])}).encode("utf-8")
            self.send_response(200)
            self.send_cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(data)
            return

        if u.path == "/qr.png":
            ip = get_local_ip()
            remote_url = f"http://{ip}:{PORT}/?t={TOKEN}"
            png = subprocess.check_output(["qrencode", "-o", "-", "-s", "5", "-m", "1", remote_url])
            self.send_response(200)
            self.send_cors()
            self.send_header("Content-Type", "image/png")
            self.end_headers()
            self.wfile.write(png)
            return

        if u.path == "/play" and self.client_address[0] == "127.0.0.1":
            stream_url = q.get("url", [""])[0]
            title = q.get("title", ["ТВ"])[0]
            if stream_url:
                threading.Thread(target=play_stream, args=(stream_url, title), daemon=True).start()
            self.send_response(204)
            self.send_cors()
            self.end_headers()
            return

        if q.get("t", [""])[0] != TOKEN:
            self.send_response(403)
            self.end_headers()
            return

        if u.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML.encode("utf-8"))
            return
        elif u.path == "/m":
            dx, dy = str(int(q["dx"][0])), str(int(q["dy"][0]))
            subprocess.Popen(["xdotool", "mousemove_relative", "--", dx, dy])
        elif u.path == "/c" and q.get("q", [""])[0] in ALLOWED_CMDS:
            threading.Thread(target=ALLOWED_CMDS[q["q"][0]], daemon=True).start()
        elif u.path == "/bs":
            n = min(int(q.get("n", ["1"])[0]), 50)
            with INPUT_LOCK:
                subprocess.run(["xdotool", "key", "--repeat", str(n), "--delay", "15", "BackSpace"])
        elif u.path == "/t":
            txt = q.get("q", [""])[0][:300]
            with INPUT_LOCK:
                p = subprocess.Popen(["xclip", "-selection", "clipboard"], stdin=subprocess.PIPE)
                p.communicate(txt.encode("utf-8"))
                subprocess.run(["xdotool", "key", "ctrl+v"])

        self.send_response(204)
        self.end_headers()

    def log_message(self, *a): pass

ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
