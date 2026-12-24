"""Standalone Longformer inference server for Hugging Face Spaces (Docker)."""
import os
import threading
from flask import Flask, jsonify, request, abort
from waitress import serve
from inference import FOLDERS, available, predict

app = Flask(__name__)
slots = threading.BoundedSemaphore(2)


def authorized():
    expected = os.environ.get('LONGFORMER_TOKEN', '').strip()
    if not expected:
        return True
    return request.headers.get('Authorization') == f'Bearer {expected}'


@app.get('/')
@app.get('/health')
def health():
    ok = all(available(k) for k in FOLDERS)
    return jsonify(ready=ok, available=[k for k in FOLDERS if available(k)]), 200 if ok else 503


@app.get('/status')
def status():
    if not authorized():
        abort(401)
    return jsonify(service='SignalGuard', available=[k for k in FOLDERS if available(k)])


@app.post('/predict')
def score():
    if not authorized():
        abort(401)
    obj = request.get_json(silent=True)
    if type(obj) != dict or type(obj.get('k')) != int or type(obj.get('rows')) != list:
        abort(400)
    if not slots.acquire(blocking=False):
        return jsonify(error='Busy, please retry.'), 503
    try:
        return jsonify(predict(obj['k'], obj['rows']))
    except ValueError:
        return jsonify(error='Invalid message prefix.'), 400
    finally:
        slots.release()


if __name__ == '__main__':
    serve(app, host='0.0.0.0', port=int(os.getenv('PORT', '7860')), threads=4, channel_timeout=180)
