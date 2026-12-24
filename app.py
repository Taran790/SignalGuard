"""Single-instance web service. Mount a persistent volume at DATA_DIR."""
import os, time, secrets, hashlib, base64, threading, json, re
from pathlib import Path
from collections import defaultdict, deque
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from flask import Flask, request, jsonify, send_from_directory, g, abort
from argon2.low_level import hash_secret_raw, Type
from cryptography.fernet import Fernet, InvalidToken

from email_validator import validate_email, EmailNotValidError
from google import genai
from google.genai import types
from inference import FOLDERS, available, predict

app = Flask(__name__, static_folder=None)
app.config['MAX_CONTENT_LENGTH'] = 2_000_000
root = Path(__file__).resolve().parent
store = Path(os.environ.get('DATA_DIR',root/'data'))
store.mkdir(parents=True,exist_ok=True)
if hasattr(os,'geteuid') and os.geteuid()==0 and str(store)=='/data':
    os.chown(store,1000,1000)
    os.setgroups([])
    os.setgid(1000)
    os.setuid(1000)
secure = os.environ.get('LOCAL_DEMO') != '1'
cookie = '__Host-sg' if secure else 'sg_preview'
sessions = {}
gemini_keys = {}
data_lock=threading.RLock()
def read_config(*names):
    for name in names:
        val = os.environ.get(name)
        if val and val.strip():
            return val.strip()
    env_file = root / '.env'
    if env_file.is_file():
        for line in env_file.read_text(encoding='utf-8', errors='ignore').splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            if k.strip() in names:
                val = v.strip().strip('"').strip("'")
                if val:
                    return val
    return ''
def env_gemini_key():
    return read_config('GEMINI_API_KEY', 'GOOGLE_API_KEY')
def supabase_cfg():
    url = read_config('SUPABASE_URL').rstrip('/')
    key = read_config('SUPABASE_SERVICE_ROLE_KEY', 'SUPABASE_KEY')
    return (url, key) if (url and key) else None
def longformer_cfg():
    url = read_config('LONGFORMER_URL').rstrip('/')
    token = read_config('LONGFORMER_TOKEN')
    return (url, token) if url else None
def gradio_call(url, api_name, args, timeout=60):
    post_req = Request(
        f'{url}/gradio_api/call/{api_name}',
        data=json.dumps({'data': args}).encode(),
        headers={'Content-Type': 'application/json', 'User-Agent': 'SignalGuard/1.0'},
        method='POST',
    )
    with urlopen(post_req, timeout=15) as resp:
        ev_id = json.loads(resp.read().decode())['event_id']
    get_req = Request(f'{url}/gradio_api/call/{api_name}/{ev_id}', headers={'User-Agent': 'SignalGuard/1.0'})
    with urlopen(get_req, timeout=timeout) as resp:
        event_type = ''
        last_data = None
        for raw_line in resp:
            line = raw_line.decode('utf-8', errors='ignore').strip()
            if line.startswith('event:'):
                event_type = line[6:].strip()
            elif line.startswith('data:'):
                payload = line[5:].strip()
                if event_type == 'complete':
                    parsed = json.loads(payload)
                    return parsed[0] if isinstance(parsed, list) and parsed else parsed
                if event_type == 'error':
                    raise RuntimeError(payload)
                last_data = payload
        if last_data is not None:
            parsed = json.loads(last_data)
            return parsed[0] if isinstance(parsed, list) and parsed else parsed
    raise RuntimeError('Empty Gradio response')
def longformer_proxy(method, path, body=None, timeout=15):
    url, token = longformer_cfg()
    if '.hf.space' in url:
        if path == '/status':
            data = gradio_call(url, 'status', [token], timeout=timeout)
        elif path == '/predict':
            data = gradio_call(url, 'predict', [body['k'], json.dumps(body['rows']), token], timeout=timeout)
        else:
            raise ValueError(path)
        if isinstance(data, dict) and data.get('status_code') in (400, 401, 503):
            return data['status_code'], data
        return 200, data
    headers = {'Content-Type': 'application/json', 'User-Agent': 'SignalGuard/1.0'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    data = json.dumps(body).encode() if body is not None else None
    req = Request(f'{url}{path}', data=data, headers=headers, method=method)
    with urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode())
def supabase_req(method, path, body=None, extra=None):
    url, key = supabase_cfg()
    headers = {'apikey': key, 'Content-Type': 'application/json'}
    if not key.startswith('sb_'):
        headers['Authorization'] = f'Bearer {key}'
    if extra:
        headers.update(extra)
    data = json.dumps(body).encode() if body is not None else None
    req = Request(f'{url}{path}', data=data, headers=headers, method=method)
    with urlopen(req, timeout=15) as resp:
        raw = resp.read()
        return json.loads(raw.decode()) if raw else None
def read_profile(uid):
    if supabase_cfg():
        rows = supabase_req('GET', f'/rest/v1/sg_accounts?uid=eq.{uid}&select=profile_b64')
        return base64.b64decode(rows[0]['profile_b64']) if rows and rows[0].get('profile_b64') else None
    profile = store / (uid + '.profile')
    with data_lock:
        return profile.read_bytes() if profile.exists() else None
def create_profile(uid, payload):
    if supabase_cfg():
        try:
            supabase_req('POST', '/rest/v1/sg_accounts', {'uid': uid, 'profile_b64': base64.b64encode(payload).decode()}, {'Prefer': 'return=minimal'})
            return True
        except HTTPError as exc:
            if exc.code == 409:
                return False
            raise
    profile = store / (uid + '.profile')
    with data_lock:
        if profile.exists():
            return False
        profile.write_bytes(payload)
        return True
def read_scans(uid):
    if supabase_cfg():
        rows = supabase_req('GET', f'/rest/v1/sg_accounts?uid=eq.{uid}&select=scans_b64')
        return base64.b64decode(rows[0]['scans_b64']) if rows and rows[0].get('scans_b64') else None
    filename = store / (uid + '.scans')
    with data_lock:
        return filename.read_bytes() if filename.exists() else None
def write_scans(uid, box, items):
    payload = box.encrypt(json.dumps(items, ensure_ascii=False).encode())
    if supabase_cfg():
        supabase_req('PATCH', f'/rest/v1/sg_accounts?uid=eq.{uid}', {'scans_b64': base64.b64encode(payload).decode()}, {'Prefer': 'return=minimal'})
        return
    with data_lock:
        (store / (uid + '.scans')).write_bytes(payload)
def derive(password,salt):
    key=hash_secret_raw(password.encode(),salt,time_cost=3,memory_cost=65536,parallelism=2,hash_len=32,type=Type.ID)
    return Fernet(base64.urlsafe_b64encode(key))

session_life = 8*3600
limiter = defaultdict(deque)
mutex = threading.Lock()
slots = threading.BoundedSemaphore(3)
auth_slots = threading.BoundedSemaphore(2)
def limit(key, maximum, window=60):
    t=time.monotonic()
    with mutex:
        if len(limiter)>5000:
            for old in list(limiter):
                if not limiter[old] or limiter[old][-1]<t-3600:del limiter[old]
            if len(limiter)>10000:abort(429)
        q=limiter[key]
        while q and q[0]<t-window:q.popleft()
        if len(q)>=maximum:abort(429)
        q.append(t)

def digest(s):
    return hashlib.sha256(s.encode()).digest()

@app.before_request
def guard():
    if request.path=='/health':return
    if request.method=='POST':
        if request.headers.get('X-SignalGuard')!='1' or not request.is_json:abort(403)
        source=request.headers.get('Origin')
        if source and source!=('https://' if secure else 'http://')+request.host:abort(403)
    g.token=digest(request.cookies.get(cookie,''))
    with data_lock:
        g.account=sessions.get(g.token)
        if g.account and g.account[-1]<=time.time():
            sessions.pop(g.token,None)
            gemini_keys.pop(g.token,None)
            g.account=None
    if not g.account and request.path not in ('/','/login','/register','/logout','/login.js','/style.css'):abort(401)

@app.after_request
def headers(resp):
    embed = request.path.startswith('/ref-paper/')
    resp.headers.update({'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'SAMEORIGIN' if embed else 'DENY','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors "+("'self'" if embed else "'none'")+"; base-uri 'none'; form-action 'self'"})
    if secure:resp.headers['Strict-Transport-Security']='max-age=31536000'
    return resp

@app.errorhandler(429)
def throttled(_):return jsonify(error='Too many attempts. Please wait before trying again.'),429

@app.get('/health')
def health():
    ok=all(available(k) for k in FOLDERS)
    remote=bool(longformer_cfg())
    if os.environ.get('REQUIRE_LONGFORMER')=='1' and not (ok or remote):
        return jsonify(ready=False,longformer=False),503
    return jsonify(ready=True,longformer=ok or remote,longformer_mode='remote' if remote else ('local' if ok else 'disabled'),storage='supabase' if supabase_cfg() else 'local'),200

@app.get('/')
def home():
    return send_from_directory(root/'dist','index.html' if g.account else 'login.html')

@app.get('/<name>')
def asset(name):
    if not re.fullmatch(r'(style\.css|(?:login|model|app)\.js|research\.pdf|paper-[1-8]\.jpg)',name):abort(404)
    return send_from_directory(root/'dist',name)

REF_PAPERS = {
    'cova': ('2604.11752', 'COVA_arXiv_2604.11752.pdf'),
    'covax': ('2606.06879', 'COVA-X_arXiv_2606.06879.pdf'),
}

@app.get('/ref-paper/<name>')
def ref_paper(name):
    if name not in REF_PAPERS:
        abort(404)
    arxiv_id, dl_name = REF_PAPERS[name]
    cached = store / f'ref_{name}.pdf'
    if not cached.exists() or cached.stat().st_size < 1000:
        from urllib.request import Request, urlopen
        req = Request(f'https://arxiv.org/pdf/{arxiv_id}', headers={'User-Agent': 'SignalGuard/1.0'})
        with urlopen(req, timeout=30) as src:
            data = src.read()
        if not data.startswith(b'%PDF'):
            abort(502)
        with data_lock:
            cached.write_bytes(data)
    download = request.args.get('download') == '1'
    return send_from_directory(store, cached.name, mimetype='application/pdf', as_attachment=download, download_name=dl_name)

@app.post('/register')
@app.post('/login')
def authenticate():
    ip=request.remote_addr
    if secure:ip=request.headers.get('X-Forwarded-For',ip).split(',')[-1].strip()
    limit(('auth',ip),30)
    obj=request.get_json()
    if not isinstance(obj,dict) or not all(type(obj.get(k))==str for k in ['email','password']):abort(400)
    password=obj['password']
    try:email=validate_email(obj['email'].strip(),check_deliverability=False).normalized.casefold()
    except EmailNotValidError:return jsonify(error='Enter a valid email address.'),400
    if not 10<=len(password)<=128:return jsonify(error='Use 10 to 128 characters for your password.'),400
    limit(('email',digest(email)),10)
    if not auth_slots.acquire(blocking=False):abort(429)
    try:
        uid=digest(email).hex()
        existing=read_profile(uid)
        salt=existing[:16] if existing else secrets.token_bytes(16)
        box=derive(password,salt)
        if request.path=='/register':
            limit(('signup',ip),12,3600)
            if not create_profile(uid,salt+box.encrypt(b'account')):return jsonify(error='Unable to register this address. Try signing in.'),409
        else:
            try:
                if not existing or box.decrypt(existing[16:])!=b'account':raise InvalidToken
            except InvalidToken:return jsonify(error='Email or password is incorrect.'),401
        sid=secrets.token_urlsafe(32)
        with data_lock:
            for old in [t for t,v in sessions.items() if v[-1]<=time.time()]:sessions.pop(old,None)
            sessions.pop(g.token,None)
            sessions[digest(sid)]=(uid,email,box,time.time()+session_life)
        result=jsonify(ok=True)
        result.set_cookie(cookie,sid,httponly=True,secure=secure,samesite='Lax',max_age=session_life,path='/')
        return result
    finally:auth_slots.release()

@app.post('/logout')
def logout():
    with data_lock:
        sessions.pop(g.token,None)
        gemini_keys.pop(g.token,None)
    resp=jsonify(ok=True)
    resp.delete_cookie(cookie,secure=secure,httponly=True,samesite='Lax',path='/')
    return resp

@app.get('/session')
def session():return jsonify(user=g.account[1])

@app.route('/history',methods=['GET','POST'])
def history():
    uid,email,box,_=g.account
    if request.method=='GET':
        raw=read_scans(uid)
        items=json.loads(box.decrypt(raw)) if raw else []
        return jsonify(user=email,scans=items)
    items=request.get_json()
    if type(items)!=list or len(items)>200:abort(400)
    for item in items:
        if type(item)!=dict or set(item)!={'name','chat','score','date'}:abort(400)
        if type(item['score'])!=int or not 0<=item['score']<=100 or not all(type(item[k])==str and len(item[k])<120 for k in ('name','date')):abort(400)
        if type(item['chat'])!=list or not 1<=len(item['chat'])<=500:abort(400)
        for r in item['chat']:
            if type(r)!=list or len(r)!=2 or type(r[0])!=int or r[0] not in (0,1) or type(r[1])!=str or not 1<=len(r[1])<=3000:abort(400)
    write_scans(uid,box,items)
    return jsonify(ok=True)

@app.get('/status')
def status():
    if longformer_cfg():
        try:
            _, data = longformer_proxy('GET', '/status', timeout=8)
            if isinstance(data, dict) and data.get('service') == 'SignalGuard':
                return jsonify(data)
        except Exception:
            pass
        return jsonify(service='SignalGuard', available=[])
    return jsonify(service='SignalGuard',available=[k for k in FOLDERS if available(k)])

@app.post('/predict')
def score():
    limit(('score',g.account[0]),30)
    obj=request.get_json()
    if type(obj)!=dict or type(obj.get('k'))!=int or type(obj.get('rows'))!=list:abort(400)
    if longformer_cfg():
        if not slots.acquire(blocking=False):return jsonify(error='Busy, please retry.'),503
        try:
            st, data = longformer_proxy('POST', '/predict', {'k': obj['k'], 'rows': obj['rows']}, timeout=110)
            return jsonify(data), st
        except HTTPError as exc:
            return jsonify(error='Invalid message prefix.' if exc.code == 400 else 'Remote Longformer unavailable.'), exc.code if exc.code in (400, 503) else 502
        except Exception:
            return jsonify(error='Remote Longformer unreachable.'), 502
        finally:
            slots.release()
    if not available(obj['k']):return jsonify(error='Longformer is local-only and not loaded here.'),503
    if not slots.acquire(blocking=False):return jsonify(error='Busy, please retry.'),503
    try:return jsonify(predict(obj['k'],obj['rows']))
    except ValueError:return jsonify(error='Invalid message prefix.'),400
    finally:slots.release()

GEMINI_MODEL = 'gemini-3.5-flash-lite'
GEMINI_MODELS = ('gemini-3.5-flash-lite', 'gemini-3.5-flash', 'gemini-2.5-flash-lite')
GEMINI_SYSTEM = (
    'You are the SignalGuard GenAI Risk Explainer assistant. '
    'SignalGuard is an early scam-compliance research analyzer with two ML models trained on synthetic COVA-X scam dialogues: '
    '(1) Browser XGBoost: 60 boosted decision trees over 8,000 speaker-tagged (attacker/victim) TF-IDF unigrams & bigrams with logistic calibration at 2, 5, and 10 message checkpoints. Because it was trained solely on synthetic scam conversations (predicting victim compliance vs refusal, not scam vs normal chat), everyday agreeable messages can score high and turns without tree-split vocabulary can yield similar scores across messages. '
    '(2) Server Longformer: a 12-layer RoBERTa-tokenized Transformer using global [CLS] attention and sliding-window local attention (512 tokens for 2/5-msg, 1024 tokens for 10-msg), returning raw uncalibrated class-1 softmax probability—so it often differs from calibrated XGBoost. '
    'Answer clearly why the models show their current behavior, reference specific messages/signals from the analyzed conversation, and explain the relevant GenAI/NLP concepts (Transformer self-attention vs TF-IDF trees, calibration, synthetic domain bias, counterfactual probing, and LLM behavioral analysis) when relevant.'
)
SIGNALS_SYSTEM = (
    'You analyze ONLY the provided Sender/Recipient conversation transcript to detect NEW behavioral or linguistic scam/compliance warning signs '
    'not already listed in existing_flags (e.g., authority impersonation, emotional manipulation, off-platform migration, advance-fee pretext, urgency pressure, compliance commitment). '
    'Only cite short verbatim phrases that actually appear in the numbered conversation message.'
)

@app.get('/genai/status')
def genai_status():
    with data_lock:
        configured = bool(gemini_keys.get(g.token) or env_gemini_key())
    return jsonify(configured=configured, model=GEMINI_MODEL)

@app.post('/chat')
def chat_genai():
    limit(('chat', g.account[0]), 20)
    obj = request.get_json()
    if type(obj) != dict:
        abort(400)
    question = obj.get('question')
    if type(question) != str or not 1 <= len(question.strip()) <= 2000:
        return jsonify(error='Enter a question between 1 and 2,000 characters.'), 400
    supplied_key = obj.get('api_key')
    with data_lock:
        if type(supplied_key) == str and supplied_key.strip():
            if len(supplied_key.strip()) > 200:
                return jsonify(error='Invalid API key format.'), 400
            gemini_keys[g.token] = supplied_key.strip()
        api_key = gemini_keys.get(g.token) or env_gemini_key()
    if not api_key:
        return jsonify(needs_key=True, error='Gemini API key required. Enter your Gemini API key below or set GEMINI_API_KEY.'), 400
    ctx = obj.get('context') if type(obj.get('context')) == dict else {}
    rows = ctx.get('chat') if type(ctx.get('chat')) == list else []
    transcript_lines = []
    for idx, r in enumerate(rows[:30], 1):
        if type(r) == list and len(r) == 2 and r[0] in (0, 1) and type(r[1]) == str:
            speaker = 'Recipient' if r[0] else 'Sender'
            transcript_lines.append(f'{idx}. {speaker}: {r[1][:500]}')
    history = obj.get('history') if type(obj.get('history')) == list else []
    hist_lines = []
    for turn in history[-8:]:
        if type(turn) == dict and turn.get('role') in ('user', 'assistant') and type(turn.get('text')) == str:
            hist_lines.append(f"{turn['role']}: {turn['text'][:500]}")
    prompt_payload = {
        'question': question.strip(),
        'scores': {
            'xgboost_pct': ctx.get('xgb_score'),
            'longformer_pct': ctx.get('lf_score'),
            'checkpoint_k': ctx.get('checkpoint'),
            'message_count': len(rows),
        },
        'existing_flags': ctx.get('flags', [])[:25],
        'model_drivers': ctx.get('model_signals', [])[:10],
        'transcript': transcript_lines,
        'prior_qa': hist_lines,
    }
    schema = types.Schema(
        type=types.Type.OBJECT,
        properties={'answer': types.Schema(type=types.Type.STRING)},
        required=['answer'],
    )
    used_model = GEMINI_MODEL
    try:
        client = genai.Client(api_key=api_key)
        resp = None
        last_exc = None
        for candidate in GEMINI_MODELS:
            try:
                resp = client.models.generate_content(
                    model=candidate,
                    contents=json.dumps(prompt_payload, ensure_ascii=False),
                    config=types.GenerateContentConfig(
                        system_instruction=GEMINI_SYSTEM,
                        response_mime_type='application/json',
                        response_schema=schema,
                        temperature=0.3,
                    ),
                )
                used_model = candidate
                break
            except Exception as exc:
                last_exc = exc
                if '404' in str(exc) or 'NOT_FOUND' in str(exc).upper():
                    continue
                raise
        if resp is None and last_exc is not None:
            raise last_exc
        parsed = json.loads(resp.text)
    except Exception as exc:
        msg = str(exc)
        if 'API_KEY' in msg.upper() or '401' in msg or '403' in msg or 'INVALID' in msg.upper():
            with data_lock:
                gemini_keys.pop(g.token, None)
            return jsonify(needs_key=True, error='Gemini API key was rejected. Check your key and try again.'), 400
        return jsonify(error='Gemini request failed. Please try again.'), 502
    return jsonify(answer=str(parsed.get('answer', '')).strip(), model=used_model)

@app.post('/signals')
def scan_signals():
    limit(('signals', g.account[0]), 20)
    obj = request.get_json()
    if type(obj) != dict or type(obj.get('chat')) != list:
        abort(400)
    rows = obj['chat']
    if not 2 <= len(rows) <= 500:
        return jsonify(warning_signs=[])
    with data_lock:
        api_key = gemini_keys.get(g.token) or env_gemini_key()
    if not api_key:
        return jsonify(needs_key=True, error='Gemini API key required.'), 400
    transcript_lines = []
    for idx, r in enumerate(rows[:30], 1):
        if type(r) == list and len(r) == 2 and r[0] in (0, 1) and type(r[1]) == str:
            speaker = 'Recipient' if r[0] else 'Sender'
            transcript_lines.append(f'{idx}. {speaker}: {r[1][:500]}')
    payload = {'transcript': transcript_lines, 'existing_flags': obj.get('flags', [])[:25]}
    schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            'warning_signs': types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        'label': types.Schema(type=types.Type.STRING),
                        'message': types.Schema(type=types.Type.INTEGER),
                        'phrase': types.Schema(type=types.Type.STRING),
                        'reason': types.Schema(type=types.Type.STRING),
                    },
                    required=['label', 'message', 'phrase', 'reason'],
                ),
            ),
        },
        required=['warning_signs'],
    )
    used_model = GEMINI_MODEL
    try:
        client = genai.Client(api_key=api_key)
        resp = None
        last_exc = None
        for candidate in GEMINI_MODELS:
            try:
                resp = client.models.generate_content(
                    model=candidate,
                    contents=json.dumps(payload, ensure_ascii=False),
                    config=types.GenerateContentConfig(
                        system_instruction=SIGNALS_SYSTEM,
                        response_mime_type='application/json',
                        response_schema=schema,
                        temperature=0.2,
                    ),
                )
                used_model = candidate
                break
            except Exception as exc:
                last_exc = exc
                if '404' in str(exc) or 'NOT_FOUND' in str(exc).upper():
                    continue
                raise
        if resp is None and last_exc is not None:
            raise last_exc
        parsed = json.loads(resp.text)
    except Exception as exc:
        msg = str(exc)
        if 'API_KEY' in msg.upper() or '401' in msg or '403' in msg or 'INVALID' in msg.upper():
            with data_lock:
                gemini_keys.pop(g.token, None)
            return jsonify(needs_key=True, error='Gemini API key was rejected.'), 400
        return jsonify(error='Signal scan failed.'), 502
    signs = []
    for item in parsed.get('warning_signs', [])[:8]:
        if type(item) != dict:
            continue
        m_idx = item.get('message')
        lbl = str(item.get('label', '')).strip()[:48]
        phr = str(item.get('phrase', '')).strip()[:120]
        rsn = str(item.get('reason', '')).strip()[:200]
        if type(m_idx) == int and 1 <= m_idx <= len(rows) and lbl and phr:
            if phr.lower() in rows[m_idx - 1][1].lower():
                signs.append({'label': lbl, 'message': m_idx, 'phrase': phr, 'reason': rsn})
    return jsonify(warning_signs=signs, model=used_model)

if __name__=='__main__':
    from waitress import serve
    serve(app,host='0.0.0.0' if secure else '127.0.0.1',port=int(os.getenv('PORT','8770')),threads=8,max_request_body_size=2000000,channel_timeout=180)

