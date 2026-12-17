"""
Local server for the talk kit. Run it with setup.bat (Windows) or setup.sh (Mac / Linux); setup picks the right options.
 - Serves the kit folder at http://localhost:8080/  (show/index.html = the show, show/presenter.html = the presenter view)
 - Relays the show <-> presenter link (/state, /cmd), saves notes (talk/notes.json) and rehearsals (rehearsals/runs)
 - Speech to text for voice cues, one of:
     whisper on an NVIDIA GPU (CUDA, float16)  - fastest, free, offline
     whisper on the CPU (int8, smaller model)  - free, offline, a little slower
     none                                       - no local model; the presenter uses ElevenLabs Scribe through /transcribe-el
   native/machine.json (written by setup) holds the choice; command-line flags override it.
"""
import argparse, json, os, site, subprocess, sys, threading, time, platform
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # the kit folder

# CUDA and cuDNN come from pip packages (nvidia-cublas-cu12, nvidia-cudnn-cu12); point Windows at their DLLs.
for base in site.getsitepackages() + [site.getusersitepackages()]:
    for sub in ("nvidia/cublas/bin", "nvidia/cudnn/bin", "nvidia/cuda_nvrtc/bin", "nvidia/cuda_runtime/bin"):
        d = os.path.join(base, *sub.split("/"))
        if os.path.isdir(d):
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
            if hasattr(os, "add_dll_directory"):
                os.add_dll_directory(d)

try:
    with open(os.path.join(HERE, "machine.json"), encoding="utf-8-sig") as f: MACHINE = json.load(f)   # utf-8-sig: Windows PowerShell writes a BOM
except (OSError, ValueError):
    MACHINE = {}
p = argparse.ArgumentParser()
p.add_argument("--engine", default=MACHINE.get("engine", "whisper"), help="whisper or none (cloud speech to text only)")
p.add_argument("--model", default=MACHINE.get("model", "auto"), help="auto, tiny.en, base.en, small.en, medium.en, large-v3-turbo")
p.add_argument("--device", default=MACHINE.get("device", "auto"), help="auto, cuda or cpu")
p.add_argument("--port", type=int, default=8080)
p.add_argument("--open", default="present", help="present (show + presenter windows), a page path, or none")
args = p.parse_args()
try:
    import numpy as np
except ImportError:
    print("  numpy is missing: run setup again."); sys.exit(1)
if args.engine == "whisper":
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("\n  !! Local Whisper isn't installed on this computer, so voice cues will use ElevenLabs Scribe (cloud).")
        print("  !! Run setup again and choose local speech to text if you want it offline.\n")
        args.engine = "none"

def gpu_name():
    try:
        return subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True, timeout=5).splitlines()[0].strip()
    except Exception:
        return ""

def talk_json():
    try:
        with open(os.path.join(ROOT, "talk", "talk.json"), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError):
        return {}
def vocabulary():
    """Names and jargon from talk.json ("vocabulary"), so speech to text spells them right. Deliberately NOT the cue phrases:
    priming Whisper with whole cue lines makes it 'hear' them when they weren't said. Keep short words that sound like
    common ones (e.g. an acronym that sounds like "AI") out of this list: they get 'heard' everywhere."""
    t = talk_json(); words = [t.get("speaker", "")] + list(t.get("vocabulary", []))
    words += [c.get("name", "") for c in (t.get("characters") or {}).values()]
    return [w for w in dict.fromkeys(w.strip() for w in words) if w]

def has_nvidia():
    try:
        subprocess.check_output(["nvidia-smi", "-L"], text=True, timeout=5); return True
    except Exception:
        return False

model = None; device = compute = "none"; GPU = ""
if args.engine == "whisper":
    if args.device == "auto": args.device = "cuda" if has_nvidia() else "cpu"
    if args.model == "auto": args.model = "small.en" if args.device == "cuda" else "base.en"
    # Use the copy in native/models/<name> when it's there, so no internet is needed (some networks block Hugging Face).
    local = os.path.join(HERE, "models", args.model)
    source = local if os.path.isfile(os.path.join(local, "model.bin")) else args.model
    print(f"\n  Loading Whisper {args.model} on {args.device.upper()}... ({'from the kit folder' if source == local else 'downloading from the internet the first time'})")
    device, compute = args.device, ("float16" if args.device == "cuda" else "int8")
    try:
        model = WhisperModel(source, device=device, compute_type=compute)
    except Exception as e:
        if device == "cuda":
            print(f"\n  !! Couldn't start on the NVIDIA GPU: {e}\n  !! Falling back to the CPU (slower). Run setup again if this keeps happening.\n")
            device, compute = "cpu", "int8"
            if args.model in ("small.en", "medium.en", "large-v3-turbo"): args.model = "base.en"; source = args.model
            model = WhisperModel(source, device=device, compute_type=compute)
        else:
            raise
    GPU = gpu_name() if device == "cuda" else ""

PROMPT = ", ".join(vocabulary())
LOCK = threading.Lock()

def transcribe(audio):
    if model is None: raise RuntimeError("local Whisper isn't installed on this computer (use ElevenLabs Scribe)")
    with LOCK:
        segments, _ = model.transcribe(audio, language="en", beam_size=1, best_of=1, temperature=0.0,
                                       condition_on_previous_text=False, without_timestamps=True,
                                       initial_prompt=PROMPT or None, vad_filter=False)
        return " ".join(s.text.strip() for s in segments).strip()

if model is not None:
    t0 = time.perf_counter(); transcribe(np.zeros(16000 * 2, dtype=np.float32))
    print(f"  Ready: Whisper {args.model} on {device.upper()} ({compute}){' | ' + GPU if GPU else ''} | warm-up {int((time.perf_counter() - t0) * 1000)} ms")
    nv = has_nvidia()
    print(f"  Speech to text: " + ("NVIDIA GPU  [OK]" if device == "cuda" else
          ("CPU  [!! this computer has an NVIDIA card but Whisper isn't using it: update the driver, then run setup again]" if nv else "CPU  [OK: no NVIDIA card on this computer]"))
          + "  |  ElevenLabs Scribe also available (pick it in the presenter view)")
else:
    print("  Speech to text: cloud only (ElevenLabs Scribe). Paste your ElevenLabs key in the presenter's System check.")

NOTES = os.path.join(ROOT, "talk", "notes.json")
# Rehearsal runs (the presenter view records them): rehearsals/runs/<id>.json, .md and .wav
RUNS = os.path.join(ROOT, "rehearsals", "runs")
import re as _re_id
def run_path(rid, ext):
    if not rid or not _re_id.fullmatch(r"[0-9A-Za-z_-]{1,60}", rid): raise ValueError("bad run id")
    os.makedirs(RUNS, exist_ok=True); return os.path.join(RUNS, rid + ext)
def pcm_to_wav(rid):
    """Wrap the raw 16 kHz mono 16-bit audio in a WAV header, so the recording opens in any player."""
    import wave
    src = run_path(rid, ".pcm")
    if not os.path.isfile(src): return False
    with open(src, "rb") as f, wave.open(run_path(rid, ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        while True:
            b = f.read(1 << 20)
            if not b: break
            w.writeframes(b)
    try: os.remove(src)
    except OSError: pass
    return True
# The show and the presenter view talk through here: the show posts where it is (/state), the presenter posts Next/Back (/cmd)
RELAY = {"state": {}, "cmds": [], "last": 0}; RELAY_LOCK = threading.Lock()   # the presenter view's notes, one entry per step

class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript",
                      ".wasm": "application/wasm", ".onnx": "application/octet-stream", ".json": "application/json"}
    def __init__(self, *a, **kw): super().__init__(*a, directory=ROOT, **kw)
    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "credentialless")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()
    def log_message(self, *a): pass
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path.startswith("/health"):
            return self._json({"ok": True, "elevenlabs": True, "engine": "faster-whisper" if model is not None else "none",
                               "model": args.model if model is not None else "", "device": device, "compute": compute, "gpu": GPU,
                               "nvidia": has_nvidia() if model is None or device != "cuda" else True, "os": platform.system()})
        if self.path.startswith("/state"):
            with RELAY_LOCK: return self._json(RELAY["state"])
        if self.path.startswith("/cmd"):
            from urllib.parse import urlparse, parse_qs
            after = int((parse_qs(urlparse(self.path).query).get("after") or ["-1"])[0])
            with RELAY_LOCK: return self._json({"last": RELAY["last"], "cmds": [c for c in RELAY["cmds"] if c["id"] > after]})
        if self.path.startswith("/rehearsal/list"):
            runs = []
            if os.path.isdir(RUNS):
                for name in sorted(os.listdir(RUNS)):
                    if not name.endswith(".json"): continue
                    try:
                        with open(os.path.join(RUNS, name), encoding="utf-8") as f: d = json.load(f)
                        runs.append({"id": d.get("id"), "label": d.get("label"), "started": d.get("started"), "total": d.get("total"),
                                     "slides": [{"name": x.get("name"), "secs": x.get("secs")} for x in d.get("slides", [])]})
                    except (OSError, ValueError): pass
            return self._json({"folder": RUNS, "runs": runs})
        if self.path.startswith("/notes"):
            try:
                with open(NOTES, encoding="utf-8") as f: return self._json(json.load(f))
            except (OSError, ValueError): return self._json({})
        rng = self.headers.get("Range")
        if rng:
            path = self.translate_path(self.path)
            if os.path.isfile(path): return self._range(path, rng)
        return super().do_GET()
    # Byte ranges let the browser jump around inside big videos (backgrounds, character clips) and loop them
    def _range(self, path, rng):
        import re as _re
        size = os.path.getsize(path); m = _re.match(r"bytes=(\d*)-(\d*)", rng.strip())
        if not m: return super().do_GET()
        a, b = m.groups()
        if a == "": start, end = max(0, size - int(b or 0)), size - 1
        else: start, end = int(a), (int(b) if b else size - 1)
        end = min(end, size - 1)
        if start > end or start >= size:
            self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.end_headers(); return
        self.send_response(206); self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}"); self.send_header("Content-Length", str(end - start + 1)); self.end_headers()
        with open(path, "rb") as f:
            f.seek(start); left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk: break
                try: self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): return
                left -= len(chunk)
    def do_POST(self):
        if self.path.startswith("/state") or self.path.startswith("/cmd"):
            n = int(self.headers.get("Content-Length", 0))
            try: data = json.loads(self.rfile.read(n) or b"{}")
            except ValueError: return self._json({"error": "bad json"}, 400)
            with RELAY_LOCK:
                if self.path.startswith("/state"): RELAY["state"] = data
                else:
                    RELAY["last"] += 1; data["id"] = RELAY["last"]; RELAY["cmds"] = (RELAY["cmds"] + [data])[-50:]
            return self._json({"ok": True})
        if self.path.startswith("/rehearsal/"):
            from urllib.parse import urlparse, parse_qs
            q = parse_qs(urlparse(self.path).query); rid = (q.get("id") or [""])[0]
            n = int(self.headers.get("Content-Length", 0)); body = self.rfile.read(n) if n else b""
            try:
                if self.path.startswith("/rehearsal/audio"):          # raw 16-bit PCM, appended as it arrives
                    with open(run_path(rid, ".pcm"), "ab") as f: f.write(body)
                    return self._json({"ok": True})
                if self.path.startswith("/rehearsal/save"):           # the log so far (autosaved), plus a readable summary
                    d = json.loads(body or b"{}")
                    md = d.pop("markdown", "")
                    with open(run_path(rid, ".json"), "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
                    if md:
                        with open(run_path(rid, ".md"), "w", encoding="utf-8") as f: f.write(md)
                    wav = pcm_to_wav(rid) if d.get("finished") else False
                    return self._json({"ok": True, "folder": RUNS, "wav": wav})
            except Exception as e: return self._json({"error": str(e)}, 400)
            return self._json({"error": "not found"}, 404)
        if self.path.startswith("/notes"):
            n = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(n) or b"{}")
                with open(NOTES, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)
                return self._json({"ok": True})
            except Exception as e: return self._json({"error": str(e)}, 500)
        if self.path.startswith("/transcribe-el"):
            return self._elevenlabs()
        if not self.path.startswith("/transcribe"):
            return self._json({"error": "not found"}, 404)
        n = int(self.headers.get("Content-Length", 0))
        audio = np.frombuffer(self.rfile.read(n), dtype=np.float32)
        t = time.perf_counter()
        try:
            text = transcribe(audio) if audio.size else ""
            self._json({"text": text, "ms": int((time.perf_counter() - t) * 1000)})
        except Exception as e:
            self._json({"error": str(e)}, 500)

def _el(self):
    """ElevenLabs Scribe (speech to text in the cloud). The presenter view sends 16 kHz float32 audio plus the key in a header;
    the key is never written anywhere. We pass the audio on as 16-bit PCM, which Scribe takes directly (fastest)."""
    import urllib.request, urllib.error, uuid
    from urllib.parse import urlparse, parse_qs
    key = self.headers.get("X-EL-Key", "").strip()
    model = (parse_qs(urlparse(self.path).query).get("model") or ["scribe_v3"])[0]
    if model not in ("scribe_v3", "scribe_v2"): model = "scribe_v3"
    n = int(self.headers.get("Content-Length", 0))
    audio = np.frombuffer(self.rfile.read(n), dtype=np.float32)
    if not key: return self._json({"error": "No ElevenLabs key"}, 400)
    if audio.size < 1600: return self._json({"text": "", "ms": 0})
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
    b = uuid.uuid4().hex; parts = []
    def field(name, val): parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode())
    for k, v in (("model_id", model), ("file_format", "pcm_s16le_16"), ("language_code", "en"), ("tag_audio_events", "false"), ("timestamps_granularity", "none")): field(k, v)
    for term in KEYTERMS: field("keyterms", term)
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="clip.pcm"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + pcm + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=b"".join(parts), method="POST",
                                 headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={b}"})
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=20) as r: d = json.loads(r.read() or b"{}")
        return self._json({"text": (d.get("text") or "").strip(), "ms": int((time.perf_counter() - t) * 1000), "model": model})
    except urllib.error.HTTPError as e:
        try: msg = json.loads(e.read() or b"{}").get("detail") or ""
        except Exception: msg = ""
        if isinstance(msg, dict): msg = msg.get("message") or msg.get("status") or ""
        return self._json({"error": f"ElevenLabs {e.code}" + (f": {msg}" if msg else (" (key rejected)" if e.code == 401 else ""))}, 502)
    except Exception as e:
        return self._json({"error": f"Couldn't reach ElevenLabs: {e}"}, 502)
Handler._elevenlabs = _el
# names and jargon Scribe should spell right (each is a "keyterm")
KEYTERMS = vocabulary()[:50]   # Scribe keyterms: from talk.json

try:
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
except OSError:
    print(f"\n  Port {args.port} is busy. Close the other window running the show and try again.")
    input("  Press Enter to close."); sys.exit(1)

url = f"http://localhost:{args.port}/" + ("show/  (plus the presenter view)" if args.open == "present" else args.open)
print(f"  Serving {ROOT}\n  Open: {url}\n  Keep this window open while presenting. Close it to stop.\n")
def find_browser():
    sysname = platform.system()
    if sysname == "Windows":
        local, pf, pf86 = os.environ.get("LOCALAPPDATA", ""), os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", "")
        exes = [os.path.join(b, *t) for b in (pf, pf86, local) for t in (("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe"))]
    elif sysname == "Darwin":
        exes = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    else:
        import shutil
        exes = [shutil.which(n) or "" for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge")]
    return next((e for e in exes if e and os.path.isfile(e)), None)

def present(port):
    """Open the show and the presenter view as two windows of one dedicated browser profile, so they can talk to each other
    (BroadcastChannel needs the same profile) and the show may play sound from the start."""
    shell = f"http://localhost:{port}/show/"; notes = f"http://localhost:{port}/show/presenter.html?mode=check"   # opens on the System check
    exe = find_browser()
    if not exe:
        import webbrowser; webbrowser.open(shell); webbrowser.open(notes)
        print("  (Chrome or Edge not found: opened your default browser. Chrome or Edge works best.)"); return
    extra = []
    if has_nvidia():
        # Laptops with two graphics chips: draw the show on the NVIDIA card, not the built-in one. Windows' per-app setting
        # ("High performance") plus Chrome's own switch. The presenter's System check shows which chip the show is using.
        extra = ["--force_high_performance_gpu"]
        if platform.system() == "Windows":
            try:
                import winreg
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences") as k:
                    winreg.SetValueEx(k, exe, 0, winreg.REG_SZ, "GpuPreference=2;")
                print("  Browser set to use the NVIDIA GPU (Windows graphics setting: High performance)")
            except Exception as e:
                print(f"  (Couldn't set the browser's graphics preference: {e})")
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache")
    profile = ["--user-data-dir=" + os.path.join(base, "Talk-Show-Browser"), "--no-first-run", "--no-default-browser-check", "--ignore-gpu-blocklist", *extra]
    print(f"  Opening window 1 of 2: the show  ({os.path.basename(exe)})")
    subprocess.Popen([exe, *profile, "--autoplay-policy=no-user-gesture-required", "--new-window", shell])
    time.sleep(3)
    print("  Opening window 2 of 2: the presenter view (starts on System check)")
    subprocess.Popen([exe, *profile, f"--app={notes}", "--window-size=1280,860"])
    print("\n  Both windows are open. Drag the show window to the projector and press F for full screen.")
    print("  The presenter view stays on your screen: System check, then Present or Rehearse.\n")

if args.open == "present":
    present(args.port)
elif args.open != "none":
    import webbrowser; webbrowser.open(url)
server.serve_forever()
