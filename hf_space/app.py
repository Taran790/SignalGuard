"""Gradio-compatible FastAPI Longformer inference backend for Hugging Face Spaces."""
import hashlib
import json
import os
import secrets
import threading
from pathlib import Path

if not hasattr(hashlib, 'file_digest'):
    def _file_digest(fileobj, digest):
        h = hashlib.new(digest)
        for chunk in iter(lambda: fileobj.read(1024 * 1024), b''):
            h.update(chunk)
        return h
    hashlib.file_digest = _file_digest

import gradio as gr
import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

try:
    import spaces
    _gpu = spaces.GPU
except Exception:
    def _gpu(fn):
        return fn

from inference import FOLDERS, available, predict
from restore_models import restore

ROOT = Path(__file__).resolve().parent
TOKEN = os.environ.get('LONGFORMER_TOKEN', '').strip()
slots = threading.BoundedSemaphore(2)
boot_error = ''


def restore_background():
    global boot_error
    try:
        checksums = json.loads((ROOT / 'checksums.json').read_text(encoding='utf-8'))
        for folder, digest in checksums.items():
            (ROOT / 'models' / folder).mkdir(parents=True, exist_ok=True)
            restore(folder, digest)
    except Exception as exc:
        boot_error = f'{type(exc).__name__}: {exc}'


threading.Thread(target=restore_background, daemon=True).start()


def check_auth(authorization: str | None):
    if not TOKEN:
        return
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail='Unauthorized')
    if not secrets.compare_digest(authorization[7:].strip(), TOKEN):
        raise HTTPException(status_code=401, detail='Unauthorized')


api = FastAPI()


@api.get('/health')
def health():
    avail = [k for k in FOLDERS if available(k)]
    return {'ready': len(avail) == len(FOLDERS), 'available': avail, 'error': boot_error or None}


@api.get('/status')
def status(authorization: str | None = Header(default=None)):
    check_auth(authorization)
    return {'service': 'SignalGuard', 'available': [k for k in FOLDERS if available(k)]}


@api.post('/predict')
async def score(request: Request, authorization: str | None = Header(default=None)):
    check_auth(authorization)
    try:
        obj = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='Invalid JSON')
    if type(obj) != dict or type(obj.get('k')) != int or type(obj.get('rows')) != list:
        raise HTTPException(status_code=400, detail='Invalid payload')
    if not available(obj['k']):
        return JSONResponse({'error': 'Model checkpoint still downloading or unavailable.'}, status_code=503)
    if not slots.acquire(blocking=False):
        return JSONResponse({'error': 'Busy, please retry.'}, status_code=503)
    try:
        return predict(obj['k'], obj['rows'])
    except ValueError:
        raise HTTPException(status_code=400, detail='Invalid message prefix.')
    finally:
        slots.release()


@_gpu
def refresh_status():
    return {'available': [k for k in FOLDERS if available(k)], 'error': boot_error or None}


with gr.Blocks(title='SignalGuard Longformer') as demo:
    gr.Markdown('# SignalGuard Longformer Backend')
    gr.Markdown('Endpoints active for Render proxy: `/health`, `/status`, `/predict`.')
    out = gr.JSON(label='Loaded checkpoints')
    gr.Button('Refresh status').click(refresh_status, outputs=out)

app = gr.mount_gradio_app(api, demo, path='/')

if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=int(os.getenv('PORT', '7860')))
