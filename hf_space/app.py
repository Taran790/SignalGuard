"""Native Gradio Longformer backend for Hugging Face Spaces (ZeroGPU & CPU compatible)."""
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


def check_token(tok):
    if not TOKEN:
        return True
    return isinstance(tok, str) and secrets.compare_digest(tok.strip(), TOKEN)


def status_api(token=''):
    if not check_token(token):
        return {'error': 'Unauthorized', 'status_code': 401}
    return {
        'service': 'SignalGuard',
        'available': [k for k in FOLDERS if available(k)],
        'error': boot_error or None,
    }


@_gpu
def gpu_probe():
    return {'service': 'SignalGuard', 'gpu_hook': True}


def predict_api(k=2, rows_json='[]', token=''):
    if not check_token(token):
        return {'error': 'Unauthorized', 'status_code': 401}
    try:
        k_int = int(k)
        rows = json.loads(rows_json) if isinstance(rows_json, str) else rows_json
    except Exception:
        return {'error': 'Invalid payload', 'status_code': 400}
    if not available(k_int):
        return {'error': 'Model checkpoint still downloading or unavailable.', 'status_code': 503}
    if not slots.acquire(blocking=False):
        return {'error': 'Busy, please retry.', 'status_code': 503}
    try:
        return predict(k_int, rows)
    except ValueError:
        return {'error': 'Invalid message prefix.', 'status_code': 400}
    finally:
        slots.release()


with gr.Blocks(title='SignalGuard Longformer') as demo:
    gr.Markdown('# SignalGuard Longformer Backend')
    gr.Markdown('Gradio API endpoints: `status` and `predict`.')
    with gr.Row():
        tok_in = gr.Textbox(label='Token (optional)', type='password', value='')
        k_in = gr.Number(label='Checkpoint k', value=2, precision=0)
    rows_in = gr.Textbox(label='Rows JSON', value='[[0,"Hello"],[1,"Hi"]]')
    out = gr.JSON(label='Output')
    with gr.Row():
        gr.Button('Status').click(status_api, inputs=[tok_in], outputs=out, api_name='status')
        gr.Button('Predict').click(predict_api, inputs=[k_in, rows_in, tok_in], outputs=out, api_name='predict')
        gr.Button('GPU Probe').click(gpu_probe, outputs=out, api_name='gpu_probe')


if __name__ == '__main__':
    demo.launch()
