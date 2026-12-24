"""Gradio + FastAPI Longformer inference backend for Hugging Face Spaces (Free SDK)."""
import json
import os
import secrets
import threading
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import gradio as gr
from inference import FOLDERS, available, predict

ROOT = Path(__file__).resolve().parent
TOKEN = os.environ.get('LONGFORMER_TOKEN', '').strip()
slots = threading.BoundedSemaphore(2)
restore_state = {'running': False, 'error': ''}


def ensure_models():
    if all(available(k) for k in FOLDERS):
        return
    restore_state['running'] = True
    try:
        from restore_models import restore
        checksums = json.loads((ROOT / 'checksums.json').read_text(encoding='utf-8'))
        for folder, digest in checksums.items():
            restore(folder, digest)
    except Exception as exc:
        restore_state['error'] = f'{type(exc).__name__}: {exc}'
    finally:
        restore_state['running'] = False


threading.Thread(target=ensure_models, daemon=True).start()


def check_auth(request: Request):
    if not TOKEN:
        return
    auth = request.headers.get('Authorization', '')
    if not (auth.startswith('Bearer ') and secrets.compare_digest(auth[7:].strip(), TOKEN)):
        raise HTTPException(status_code=401, detail='Unauthorized')


api = FastAPI(title='SignalGuard Longformer')


@api.get('/health')
def health():
    ready = [k for k in FOLDERS if available(k)]
    return {'ready': len(ready) == len(FOLDERS), 'available': ready, 'downloading': restore_state['running'], 'error': restore_state['error'], 'service': 'SignalGuard'}


@api.get('/status')
def status(request: Request):
    check_auth(request)
    return {'service': 'SignalGuard', 'available': [k for k in FOLDERS if available(k)]}


@api.post('/predict')
async def score(request: Request):
    check_auth(request)
    try:
        obj = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='Invalid JSON')
    if type(obj) != dict or type(obj.get('k')) != int or type(obj.get('rows')) != list:
        raise HTTPException(status_code=400, detail='Invalid payload')
    if not available(obj['k']):
        return JSONResponse({'error': 'Model checkpoint still loading.'}, status_code=503)
    if not slots.acquire(blocking=False):
        return JSONResponse({'error': 'Busy, please retry.'}, status_code=503)
    try:
        return predict(obj['k'], obj['rows'])
    except ValueError:
        return JSONResponse({'error': 'Invalid message prefix.'}, status_code=400)
    finally:
        slots.release()


def status_md():
    ready = [k for k in FOLDERS if available(k)]
    return f"Loaded checkpoints: **{ready or 'None yet'}** | Downloading: **{restore_state['running']}**" + (f" | Error: `{restore_state['error']}`" if restore_state['error'] else '')


with gr.Blocks(title='SignalGuard Longformer') as demo:
    gr.Markdown('# SignalGuard Longformer Service\nServes `/status` and `/predict` for SignalGuard.')
    out = gr.Markdown(value=status_md)
    gr.Button('Refresh model status').click(fn=status_md, outputs=out)


app = gr.mount_gradio_app(api, demo, path='/')

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=int(os.getenv('PORT', '7860')))
