FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1 PORT=7860
WORKDIR /app
RUN useradd -m -u 1000 user
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -c "from pathlib import Path; from urllib.request import urlopen; base='https://raw.githubusercontent.com/Taran790/SignalGuard/main'; [((p:=Path(f)).parent.mkdir(parents=True,exist_ok=True), p.write_bytes(urlopen(f'{base}/{f}',timeout=30).read())) for f in ['inference.py','restore_models.py','checksums.json'] + [f'models/{m}/{n}' for m in ('longformer_2msg_full','longformer_5msg_best','longformer_10msg_best') for n in ('config.json','tokenizer.json','tokenizer_config.json')]]"
RUN python restore_models.py
COPY server.py .
USER user
EXPOSE 7860
CMD ["python","server.py"]
