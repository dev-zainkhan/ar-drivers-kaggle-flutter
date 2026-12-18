# Augmented Reality for Drivers: Kaggle + ngrok + Flutter

Run our live backend on a free Kaggle GPU and use it from the Flutter app anywhere, through an
ngrok address. The backend code itself is in
[ar-drivers-live-backend](https://github.com/dev-zainkhan/ar-drivers-live-backend); the notebook
downloads it.

**Group members:** Zain ul Abideen (2023-Arid-3763), M. Bilawal Pervaiz (2023-Arid-3763),
Alishba Naseer (2023-Arid-3611), M. Bilal (2023-Arid-3761)

| Folder | What |
| --- | --- |
| `kaggle/ar_drivers_backend_kaggle.ipynb` | The notebook: GPU check, get the backend, install, settings, start the server, ngrok, watch |
| `kaggle/make_notebook.py` | Writes the notebook again after a change (`python kaggle/make_notebook.py`) |
| `flutter_app/` | The Flutter app, updated for the live backend and ngrok addresses |

## 1. Start the backend on Kaggle

1. kaggle.com → **Create → New Notebook → File → Import Notebook** → choose
   `kaggle/ar_drivers_backend_kaggle.ipynb`.
2. Right panel: **Accelerator: GPU T4 x2**, **Internet: On** (needs a phone-verified Kaggle account).
3. **Add-ons → Secrets → Add a new secret**: label `NGROK_AUTHTOKEN`, value = your token from
   https://dashboard.ngrok.com/get-started/your-authtoken. Tick it for this notebook.
4. **Run All**. The ngrok cell prints an address like `https://ab12-34-56.ngrok-free.app`.

Keep the notebook tab open: the last-but-one cell keeps the session busy and prints every camera once a
minute. Kaggle sessions stop after at most 12 hours.

**Data:** every frame goes through ngrok. The free ngrok plan has a monthly data limit (see your ngrok
dashboard), so the notebook starts in light mode (front 15 frames a second, back 8, sides 6, 640x360).
Set `LIGHT_MODE = False` in the settings cell for full quality.

## 2. Connect the Flutter app

Type the ngrok address (with `https://`) in the app's **Server address** box. The app uses `wss://`
for the live socket by itself. Typing the address followed by `/camera` opens the backup videos page.

Build and install: `flutter_app\run.bat` (needs the Flutter SDK and Android SDK), or
`flutter_app\build_apk.bat` for the APK only.

## 3. Cameras

- **Backup videos** (default): the four road videos play as live cameras, frame by frame, on Kaggle.
- **A phone as a live camera**: open `<ngrok address>/camera/live.html` in Chrome on the phone (press
  **Visit Site** on ngrok's first page), choose a position and **Phone camera**. ngrok gives HTTPS,
  so the phone camera and motion sensors work. The phone replaces that position's backup video.

## What changed in the Flutter app (compared with the team's earlier app)

- The processed-video player and the `playlist` handling are removed: every camera shows its live
  frames with boxes drawn by the app.
- Every request sends the `ngrok-skip-browser-warning` header (ngrok's free plan otherwise answers some
  clients with a warning page). Incident pictures and videos send it too.
- The start screen says how to type a Kaggle/ngrok address. `https://` addresses stay https (and wss).

Tests: `cd flutter_app && flutter test`
