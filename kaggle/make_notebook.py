"""Write ar_drivers_backend_kaggle.ipynb: the live backend on a Kaggle GPU, reachable through ngrok.

The notebook clones https://github.com/dev-zainkhan/ar-drivers-live-backend, installs it (Kaggle
already has PyTorch with CUDA), starts the server and opens an ngrok tunnel. The Flutter app (and the
phone camera page) then use the https://....ngrok-free.app address.

Run:  python kaggle/make_notebook.py
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "ar_drivers_backend_kaggle.ipynb"


def md(text: str) -> dict:
    """A markdown cell."""
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(keepends=True)}


def code(text: str) -> dict:
    """A code cell with no output."""
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": text.strip("\n").splitlines(keepends=True)}


CELLS = [
    md("""
# Augmented Reality for Drivers: live backend on Kaggle + ngrok

The server checks camera frames **one at a time** on Kaggle's GPU. ngrok gives it a public
`https://....ngrok-free.app` address, so the Flutter app and phones can reach it from anywhere.

**Before you run (once):**
1. **Settings → Accelerator → GPU T4 x2** (a T4; the P100 may not work with Kaggle's PyTorch).
2. **Settings → Internet → On** (needs a phone-verified Kaggle account).
3. **Add-ons → Secrets → Add a new secret**: label `NGROK_AUTHTOKEN`, value = your token from
   https://dashboard.ngrok.com/get-started/your-authtoken . Tick it for this notebook.
   The token is read from Kaggle Secrets; never paste it into a cell.

Then **Run All**. The ngrok cell prints the address to type in the app.

**Data use:** every frame of every camera goes through ngrok (up and down). The free ngrok plan has a
monthly data limit (see your ngrok dashboard), so the settings cell below starts in *light mode*
(fewer frames, smaller pictures). Turn `LIGHT_MODE = False` for full quality.
"""),
    md("## 1. GPU check"),
    code("""
!nvidia-smi --query-gpu=name,memory.total --format=csv
import torch
print("torch", torch.__version__, "| CUDA:", torch.cuda.is_available(),
      "|", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no GPU: turn on GPU T4 in Settings")
"""),
    md("## 2. Get the backend code"),
    code("""
import os, subprocess
REPO = "https://github.com/dev-zainkhan/ar-drivers-live-backend"
HOME = "/kaggle/working/backend"
if not os.path.isdir(HOME):
    subprocess.run(["git", "clone", "--depth", "1", REPO, HOME], check=True)
else:
    subprocess.run(["git", "-C", HOME, "pull", "--ff-only"], check=False)
print(subprocess.run(["git", "-C", HOME, "log", "-1", "--format=%h %s"], capture_output=True, text=True).stdout)
"""),
    md("## 3. Install (PyTorch is already on Kaggle, so it is not installed again)"),
    code("""
!pip install -q -r /kaggle/working/backend/server/requirements.txt pyngrok
!pip install -q easyocr==1.7.2 --no-deps
# sign board reading models (English + Urdu, about 300 MB, once per session)
!python /kaggle/working/backend/server/tools/download_ocr_models.py > /dev/null && echo "OCR models ready"
"""),
    md("""
## 4. Settings for Kaggle

`LIGHT_MODE` sends fewer and smaller frames through ngrok. `BACKUP_ON_START` plays the four backup
road videos as live cameras when no phone is connected (a phone on a position replaces its video).
"""),
    code("""
LIGHT_MODE = True
BACKUP_ON_START = True

import json
light = {
    "camera_stream": {"front": {"fps": 15, "width": 640, "height": 360},
                      "back": {"fps": 8, "width": 640, "height": 360},
                      "left": {"fps": 6, "width": 640, "height": 360},
                      "right": {"fps": 6, "width": 640, "height": 360}},
    "jpeg_quality": 0.6,
}
overrides = {"backup_on_start": BACKUP_ON_START, **(light if LIGHT_MODE else {})}
# The server reads its starting settings from team_settings.json (written into its database once).
path = "/kaggle/working/backend/server/team_settings.json"
data = json.load(open(path))
data.update(overrides)
json.dump(data, open(path, "w"), indent=2)
print("light mode" if LIGHT_MODE else "full quality", "| backup videos at start:", BACKUP_ON_START)
"""),
    md("## 5. Start the server (port 8000, in the background)"),
    code("""
import subprocess, sys, time, urllib.request, json

def get(path):
    \"\"\"GET a JSON route of the local server.\"\"\"
    with urllib.request.urlopen("http://127.0.0.1:8000" + path, timeout=5) as r:
        return json.load(r)

try:
    server.terminate()  # started before in this session: restart it
    time.sleep(2)
except NameError:
    pass
log = open("/kaggle/working/server.log", "w")
server = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", "/kaggle/working/backend/server",
     "--host", "0.0.0.0", "--port", "8000", "--ws-per-message-deflate", "false"],
    stdout=log, stderr=subprocess.STDOUT)
for _ in range(120):
    time.sleep(2)
    if server.poll() is not None:
        raise RuntimeError("the server stopped: see /kaggle/working/server.log\\n" + open("/kaggle/working/server.log").read()[-3000:])
    try:
        if get("/api/health")["detector"] == "ready":
            break
    except Exception:
        pass
print(get("/api/health"))
"""),
    md("## 6. ngrok: the public address"),
    code("""
from pyngrok import conf, ngrok

try:
    from kaggle_secrets import UserSecretsClient
    token = UserSecretsClient().get_secret("NGROK_AUTHTOKEN")
except Exception:
    token = None
if not token:
    raise SystemExit("Add the secret NGROK_AUTHTOKEN (Add-ons -> Secrets) and tick it for this notebook, then run this cell again.")
conf.get_default().auth_token = token
ngrok.kill()
tunnel = ngrok.connect(8000, "http")
URL = tunnel.public_url.replace("http://", "https://")
print("In the Flutter app type :", URL)
print("Phone as a live camera  :", URL + "/camera/live.html   (open in Chrome, press 'Visit Site' once)")
print("Backup videos page      :", URL + "/camera")
print("API page                :", URL + "/docs")
"""),
    md("""
## 7. Keep it running and watch it

This cell keeps the session busy and prints every camera once a minute. Stop it with the ■ button
(the server keeps running until the session ends). Kaggle sessions end after at most 12 hours.
"""),
    code("""
import time
try:
    while server.poll() is None:
        s = get("/api/status")
        line = " | ".join(f"{c}: {v['status']}{' (' + v['source'] + ')' if v['source'] else ''} "
                          f"in {v['in_fps']} checked {v['det_fps']}" for c, v in s["cameras"].items())
        print(time.strftime("%H:%M:%S"), line, flush=True)
        time.sleep(60)
    print("the server stopped: last lines of the log\\n", open("/kaggle/working/server.log").read()[-3000:])
except KeyboardInterrupt:
    print("watching stopped; the server is still running at", URL)
"""),
    md("## 8. Stop everything"),
    code("""
ngrok.kill()
server.terminate()
print("stopped")
"""),
]

NOTEBOOK = {
    "cells": CELLS,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
        "kaggle": {"accelerator": "nvidiaTeslaT4", "isInternetEnabled": True, "isGpuEnabled": True},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

if __name__ == "__main__":
    OUT.write_text(json.dumps(NOTEBOOK, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("written", OUT)
