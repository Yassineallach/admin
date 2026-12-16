"""Deploy a voice server on Modal (https://modal.com): a fixed address, no notebook or tunnel, GPU billed
per second only while it runs, and it shuts down by itself when idle. Modal's free plan includes
monthly credits.

One-time setup on a PC (Python 3.10+):

    pip install modal
    modal setup                                   # log in once (opens the browser)

Deploy a model (run from this folder; pick one or deploy several, each gets its own address):

    MODEL=omnivoice modal deploy modal_app.py           # https://<you>--voice-omnivoice-serve.modal.run
    MODEL=voxcpm modal deploy modal_app.py              # VoxCPM2
    MODEL=chatterbox modal deploy modal_app.py          # Chatterbox Multilingual V3
    MODEL=chatterbox-turbo modal deploy modal_app.py    # Chatterbox-Turbo

(On Windows PowerShell: `$env:MODEL="omnivoice"; modal deploy modal_app.py`.)
Put the printed https://…modal.run address in the app's Settings → Server URL.

Optional: MODAL_GPU=L4 (faster, costs more per hour than the default T4). Optional API key:
`modal secret create voice-key VOXCPM_API_KEY=<key>` and set USE_API_KEY=1 when deploying.
"""

import os

import modal

ENGINES = {
    # name: (server.py engine, extra environment, pip packages)
    "voxcpm": ("voxcpm", {}, ["voxcpm", "librosa"]),
    "omnivoice": ("omnivoice", {}, ["omnivoice"]),
    # setuptools<81: Chatterbox's watermark library imports pkg_resources.
    "chatterbox": ("chatterbox", {"CHATTERBOX_VARIANT": "multilingual"}, ["chatterbox-tts", "setuptools<81"]),
    "chatterbox-turbo": ("chatterbox", {"CHATTERBOX_VARIANT": "turbo"}, ["chatterbox-tts", "setuptools<81"]),
}

MODEL = os.environ.get("MODEL", "voxcpm").lower()
if MODEL not in ENGINES:
    raise SystemExit(f"MODEL must be one of {', '.join(ENGINES)} (IndexTTS-2.5 runs in the notebooks only)")
engine, extra_env, packages = ENGINES[MODEL]

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ffmpeg", "git")
    .pip_install(*packages, "fastapi", "python-multipart", "soundfile")
    .env({"HF_HOME": "/cache/huggingface", "TTS_ENGINE": engine, **extra_env})
    .add_local_file("server.py", "/root/server.py")
)

# Keeps downloaded models between starts so they aren't fetched every time.
cache = modal.Volume.from_name("voice-models-cache", create_if_missing=True)

app = modal.App(f"voice-{MODEL}")


@app.function(
    image=image,
    gpu=os.environ.get("MODAL_GPU", "T4"),
    volumes={"/cache": cache},
    scaledown_window=300,  # stays on 5 minutes after the last request, then stops costing anything
    timeout=3600,
    # One container: the clip queue lives in its memory, so every request must reach the same one.
    max_containers=1,
    secrets=[modal.Secret.from_name("voice-key")] if os.environ.get("USE_API_KEY") == "1" else [],
)
@modal.concurrent(max_inputs=20)  # status checks must get through while a clip is generating
@modal.asgi_app()
def serve():
    import sys
    import threading
    import time

    sys.path.insert(0, "/root")
    import server

    # Answer right away ("still loading", which the app waits on) instead of holding the first
    # request while the model loads; save the downloaded files once it has.
    server.start_loading()

    def keep_downloads():
        while server._engine is None and server._load_error is None:
            time.sleep(5)
        cache.commit()

    threading.Thread(target=keep_downloads, daemon=True).start()
    return server.app
