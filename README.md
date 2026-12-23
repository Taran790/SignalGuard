# SignalGuard

[Open SignalGuard](https://signalguard-production.up.railway.app) · [Model release](https://github.com/UtkarshGupta0912/SignalGuard/releases/tag/models-v1)

SignalGuard compares early compliance estimates in synthetic scam conversations. Create an account with email and password, choose a sample, and press **Replay**. Both models process the same first 2, 5 and 10 messages. Research contains the eight-page paper with author details removed.

## Models

The browser evaluates the calibrated TF-IDF and XGBoost checkpoints. The Python service uses the original Longformer tensors with memory-mapped projections, a global classification token and local attention. It reports the raw class 1 softmax. Scores represent compliance under a synthetic scam scenario and do not establish fraud or safety. The two scores have different calibration.

The 2- and 5-message classifiers use a 512-token limit. The 10-message classifier uses 1,024 tokens. The Docker build downloads the three files directly from the GitHub release and verifies them using SHA-256. There is no dependency on Google Drive, a desktop server or an external inference API.

## Docker

Run these commands from the repository root. The first build needs network access and about 1.8 GB of model downloads.

```sh
docker build -t signalguard .
docker run --rm -p 127.0.0.1:7860:7860 -v signalguard-data:/data signalguard
```

Use HTTPS in front of the container for production. Set the proxy to preserve the Host header. Railway uses a persistent /data volume, PORT=7860, a /health check and idle sleep. For a local HTTP demo, use the Python preview below.

## Python preview

Use Python 3.12 and a virtual environment. The following example uses a POSIX shell.

```sh
pip install -r requirements.txt
python restore_models.py
python -m unittest -v
TEST_MODELS=1 python -m unittest -v
LOCAL_DEMO=1 PORT=8770 python app.py
```

Open http://127.0.0.1:8770. Keep LOCAL_DEMO unset in production. The live service listens on PORT behind an HTTPS proxy and requires a persistent writable /data volume with one service instance. The health endpoint is /health.

## Privacy

Only use anonymized examples. Longformer receives the prefix for inference. Selecting Save scan stores an encrypted copy of the visible transcript for the account. The service uses a password-derived key and a per-account salt. Sessions expire after eight hours or a process restart. Email is the sign-in identifier. There is no email ownership verification or password recovery. Do not reuse passwords. Never commit account records, local environment files or access tokens.

