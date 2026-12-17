# VoxCPM Studio — Android voice generator for VoxCPM2, IndexTTS-2.5, OmniVoice and Chatterbox

An Android app (Kotlin + Jetpack Compose) for generating speech with
[VoxCPM2](https://github.com/OpenBMB/VoxCPM) (`openbmb/VoxCPM2`, 48 kHz, 30 languages) or
[IndexTTS-2.5](https://github.com/index-tts/index-tts) (`IndexTeam/IndexTTS-2.5`, 22 kHz,
English / Chinese / Japanese / Spanish / Arabic, emotion control) or
[OmniVoice](https://github.com/k2-fsa/OmniVoice) (`k2-fsa/OmniVoice`, 24 kHz, 600+ languages) or
[Chatterbox](https://github.com/resemble-ai/chatterbox) (`ResembleAI/chatterbox` Multilingual V3,
24 kHz, 23 languages; or Chatterbox-Turbo, English).

Both models need a GPU, so they can't run inside a phone. The app is a client: it sends requests
to a small server (`server/server.py`) that runs one of the models on a PC or in Google Colab /
Kaggle. The server tells the app which model it runs, and the Generate page shows the controls
that model supports.

```
Android app  ──HTTP (multipart)──▶  server.py --engine voxcpm | indextts  ──▶  GPU
             ◀──────── WAV ────────
```

| | VoxCPM2 | IndexTTS-2.5 | OmniVoice | Chatterbox (Multilingual V3 / Turbo) |
|---|---|---|---|---|
| Voice | default voice, voice design, cloning | cloning only (needs a reference voice) | default voice, voice design (fixed attributes), cloning | built-in voice, cloning |
| Control | style text, CFG, inference steps | 8 emotions + strength, emotion description, speech length | CFG, diffusion steps, speech length, tags like `[laughter]` | expressiveness, CFG (0–1); Turbo: tags like `[laugh]` |
| Languages | 30, detected automatically | EN, ZH, JA, ES, AR (auto-detected or picked) | 600+, detected automatically | 23 (pick Latin-script ones; others detected); Turbo: English |
| Download | ~5 GB | ~8.5 GB | ~3.3 GB | ~3.2 GB / ~3 GB |
| License | Apache-2.0 | bilibili Model Use License (large companies need a separate license; read it before commercial use) | Apache-2.0 | MIT; no longer maintained by Resemble AI; output carries an inaudible Perth watermark |

## Features

- **Default** — VoxCPM2 picks a voice that fits the text.
- **Voice design** — describe a voice ("A young woman, gentle and sweet voice") with presets.
- **Voice clone** — pick an audio file or record from the mic. Add the clip's transcript for
  the closest match (VoxCPM2 "ultimate cloning"), plus optional style control
  ("slightly faster, cheerful tone").
- **Multiple texts** — turn it on and every line of the text box becomes its own clip, made
  one after another with the same voice settings. Stop any time; play all clips in a row.
- Live timer while generating: time elapsed, estimated time left and a progress bar. The
  estimate learns your server's speed from earlier generations.
- **Resume** — if generation is interrupted (Stop, a server or network error, or the app being
  closed), the unfinished run is saved and a Resume card continues from the first missing clip.
- **Regenerate** any clip — edit its text first if you like, keep or change the seed, and the new
  audio replaces the old one with the same voice settings (including the clone reference).
- **My voices** — save a cloned voice (clip + transcript) under a name and pick it with one tap
  next time; listen, rename or delete saved voices. The last used voice is remembered.
- **Download all (ZIP)** — save a batch (or the whole history) as one zip: audio only, texts only
  (`1.txt`, `2.txt`, … with each clip's text) or both, with clips named
  `1.wav`, `2.wav`, … in order.
- Advanced: CFG guidance, inference steps, seed (shown after each run so you can reproduce it).
- History with play, save to device, share, reuse settings, delete.
- Share text from any app into VoxCPM Studio to speak it.
- Optional API key to protect your server.

## 1. Start a server

**Free, no GPU needed: Google Colab**

1. Open `server/VoxCPM_Server_Colab.ipynb` in [Colab](https://colab.research.google.com)
   (File → Upload notebook, or open it from GitHub).
2. Runtime → Change runtime type → **T4 GPU**.
3. Run all cells. The last cell prints a URL like `https://xxxx.trycloudflare.com`.

**No GPU left?** In Colab, keep the runtime type as **CPU** and run the same notebook. The server
detects there's no GPU and loads the model in a way that fits the free CPU machine's memory. It is
slow (roughly 10–25× slower than real time, i.e. 1–3 minutes per sentence); set **Inference steps
to 4** in the app's Advanced settings to roughly halve the time.

When you're done in Colab, use **Runtime → Disconnect and delete runtime** — an idle
runtime still uses up your free GPU time.

**Colab limit reached? Kaggle (free, about 30 GPU hours per week)**

1. Sign in at [kaggle.com](https://www.kaggle.com) and verify your phone number once
   (Settings → Phone verification; needed for GPU and Internet).
2. Create → New Notebook → File → Import Notebook → upload `server/VoxCPM_Server_Kaggle.ipynb`.
   No file to upload? Create a new notebook instead and paste this into its single cell:
   ```python
   MODEL = "OmniVoice"   # or "VoxCPM2", "IndexTTS-2.5", "Chatterbox", "Chatterbox-Turbo"
   API_KEY = ""          # optional: same key as in the app's Settings
   import json, urllib.request
   nb = json.load(urllib.request.urlopen("https://raw.githubusercontent.com/yassineallach/admin/claude/android-voxcpm-voice-app-8pkl1u/voxcpm-app/server/VoxCPM_Server_Kaggle.ipynb"))
   for cell in nb["cells"][2:5]:  # install, start the server, open the tunnel
       result = get_ipython().run_cell("".join(cell["source"]))
       if not result.success:
           raise SystemExit("Stopped: see the error above.")
   ```
3. Right-hand panel → Session options: **Accelerator: GPU T4 x2**, **Internet: on**.
4. **Run All**, then paste the printed `trycloudflare.com` URL into the app.
   Stop the session when done so your weekly hours aren't wasted.

**Modal and Lightning AI:** see the sections below.

**OmniVoice:** set `MODEL = "OmniVoice"` in the notebook's first cell. On your own PC:
`pip install omnivoice fastapi "uvicorn[standard]" python-multipart soundfile`, then
`python server.py --engine omnivoice`. Voice design only accepts its attribute words (gender,
age, pitch, whisper, accent), e.g. `female, young adult, british accent`. Leaving the clone
transcript empty makes it transcribe the clip with Whisper (an extra ~1.6 GB download).

**Chatterbox:** set `MODEL = "Chatterbox"` (or `"Chatterbox-Turbo"`) in the notebook. Chatterbox
pins PyTorch 2.6 and NumPy 1.x, so the notebook installs it into its own Python 3.11 environment
(`cbenv`). On your own PC: `uv venv -p 3.11 cbenv && uv pip install --python cbenv/bin/python
chatterbox-tts "setuptools<81" fastapi "uvicorn[standard]" python-multipart soundfile` (its watermark
library needs `pkg_resources`, which setuptools 81+ no longer includes), then
`cbenv/bin/python server.py --engine chatterbox` (add `--chatterbox-variant turbo` for Turbo).

**IndexTTS-2.5:** in the Colab or Kaggle notebook set `MODEL = "IndexTTS-2.5"` in the first cell.
The notebook clones [index-tts](https://github.com/index-tts/index-tts), builds its Python 3.11
environment with `uv sync`, downloads the weights (~5.5 GB) and starts
`server.py --engine indextts` from that folder. On your own PC:

```bash
git clone https://github.com/index-tts/index-tts.git && cd index-tts
pip install -U uv && uv sync
uv pip install --python .venv/bin/python fastapi "uvicorn[standard]" python-multipart soundfile
.venv/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('IndexTeam/IndexTTS-2.5', local_dir='checkpoints')"
.venv/bin/python /path/to/voxcpm-app/server/server.py --engine indextts --model-dir checkpoints --port 8000
```

Emotion descriptions use IndexTTS's small Qwen emotion model, which is loaded on GPU only
(`INDEXTTS_QWEN_EMO=1` forces it on). The Modal deployment runs VoxCPM2 only.

**A link that keeps working: ngrok.** Cloudflare's free quick tunnels stopped connecting from
Colab and Kaggle at times; the notebooks then fall back to Pinggy (60-minute links). With a free
[ngrok](https://ngrok.com) account the notebook uses ngrok first, and with ngrok's free static
domain the address never changes. Store your authtoken and domain as secrets named `NGROK_TOKEN`
and `NGROK_DOMAIN` (Colab: 🔑 Secrets with notebook access; Kaggle: Add-ons → Secrets, attached to
the notebook), or type them in the notebook's first cell.

**Your own PC (NVIDIA GPU, Python 3.10–3.12, CUDA 12+)**

```bash
cd voxcpm-app/server
pip install -r requirements.txt
python server.py --host 0.0.0.0 --port 8000
# optional: VOXCPM_API_KEY=secret python server.py
```

The phone must be on the same Wi-Fi; use `http://<your-PC-IP>:8000` in the app.
The first start downloads the model (~5 GB) from Hugging Face.

The app's **Settings → Start a free server** card picks the model and opens a ready-made Colab or
Kaggle notebook for it (`server/notebooks/`, generated by `python server/make_notebooks.py` from the
two main notebooks; run it again after editing them).

## Modal: a fixed address without a notebook

[Modal](https://modal.com) runs the server on demand: no notebook, no tunnel, no queue, and the
address never changes. Its free plan includes monthly credit that only counts while the server is
on; it switches itself off 5 minutes after the last request. Modal runs VoxCPM2, OmniVoice,
Chatterbox and Chatterbox-Turbo (IndexTTS-2.5 needs a notebook).

**From your phone (no PC):** open the
[Modal setup notebook in Colab](https://colab.research.google.com/github/yassineallach/admin/blob/claude/android-voxcpm-voice-app-8pkl1u/voxcpm-app/server/Modal_Deploy_Colab.ipynb).
It needs no GPU, so there is no queue:

1. Make a free account at modal.com, then open **Settings → API Tokens → New Token**: copy the
   **Token ID** (`ak-…`) and **Token Secret** (`as-…`).
2. In the Colab notebook, click 🔑 **Secrets** on the left and add them as `MODAL_TOKEN_ID` and
   `MODAL_TOKEN_SECRET` (switch on notebook access), or type them in its first cell.
3. Pick the model and **Runtime → Run all**. It prints your address
   (`https://<you>--voice-<model>-serve.modal.run`); put it in the app's Settings → Server URL once.

**Or from a PC** with Python 3.10 or newer:

1. Make a free account at modal.com.
2. Download this project (on GitHub: Code → Download ZIP) and unzip it.
3. Open a terminal in `voxcpm-app/server` and run:
   ```bash
   pip install modal
   modal setup                                  # opens the browser to log in
   MODEL=omnivoice modal deploy modal_app.py    # or voxcpm, chatterbox, chatterbox-turbo
   ```
   On Windows PowerShell use `$env:MODEL="omnivoice"; modal deploy modal_app.py`.
4. It prints an address like `https://<you>--voice-omnivoice-serve.modal.run`. Put it in the app's
   **Settings → Server URL** once.

Each model you deploy gets its own address. After a break, the first clip waits a few minutes while
the model starts; the app shows "server is loading the model" meanwhile. To update after changes
here, run the same `modal deploy` command again. `MODAL_GPU=L4` picks a faster GPU (costs more per
hour than the default T4).

## Lightning AI

[Lightning AI](https://lightning.ai) Studios are cloud machines with a GPU and free monthly hours;
what you install stays there between sessions. In the app, pick the model and tap **Copy command**
under Lightning AI, open a Studio with a GPU (T4 or L4), paste the command in its terminal, open the
downloaded `Lightning_<model>.ipynb` and Run All. For a fixed ngrok address, add `NGROK_TOKEN` to
the Studio's environment variables / secrets. Stop the Studio when you're done.

## 2. Install the app

- Download the APK from the **Actions** tab (workflow "VoxCPM Studio APK" → artifact), or
- build it: open `voxcpm-app/android` in Android Studio and press Run, or
  `cd voxcpm-app/android && ./gradlew assembleDebug`
  (APK at `app/build/outputs/apk/debug/app-debug.apk`).

Android only installs an update signed with the same key as the installed app. Builds use
`android/app/voxcpm-studio.keystore` (or the file in `VOXCPM_KEYSTORE`) when it exists; it is kept
out of git, so store it somewhere safe and put it back before building. Without it, builds are signed
with the machine's debug key and can't update a copy signed with the studio key.

Open the app → **Settings** → paste the server URL (and API key if you set one) →
**Test connection** → go to **Generate**.

## Server API

| Method | Path      | Description |
|--------|-----------|-------------|
| GET    | `/health` | `{"status","model","sample_rate"}` |
| POST   | `/tts`    | multipart form → `audio/wav` in one request |
| POST   | `/jobs`   | same form → `{"id","status","position"}`; generation runs in the background |
| GET    | `/jobs/{id}` | `{"status": queued/running/done/error/cancelled, "position", "error"}` |
| GET    | `/jobs/{id}/audio` | `audio/wav` once the job is done |
| DELETE | `/jobs/{id}` | cancel |

The app uses `/jobs` and polls every 2 s, so no request lasts long enough for a tunnel to cut it
(Cloudflare quick tunnels end requests after ~100 s with error 524). With older servers it falls
back to `/tts`.

`/tts` and `/jobs` fields: `text` (required), `control` (VoxCPM2: voice description / style sent
as a `(…)` prefix; IndexTTS-2.5: emotion description), `reference_audio` (file, enables cloning),
`prompt_text` (transcript of the reference, VoxCPM2), `cfg_value` (default 2.0) and
`inference_timesteps` (default 10) for VoxCPM2, `language` (`auto`/`en`/`zh`/`ja`/`es`/`ar`),
`emo_vector` (8 comma-separated values: happy, angry, sad, afraid, disgusted, melancholic,
surprised, calm), `emo_alpha` and `duration_factor` (0.5–2.0) for IndexTTS-2.5, `exaggeration` (0.25–2.0) for
Chatterbox, and `seed`.
`/health` returns the `engine` and its `capabilities`.
Response headers: `X-Seed`, `X-Duration`, `X-Sample-Rate`, `X-Generation-Seconds`.

Auth (when `VOXCPM_API_KEY` is set): `Authorization: Bearer <key>` or `X-API-Key: <key>`.

Environment variables: `VOXCPM_MODEL` (default `openbmb/VoxCPM2`), `VOXCPM_API_KEY`,
`VOXCPM_MAX_CHARS` (default 2000).

Please use voice cloning only with voices you have permission to use.
