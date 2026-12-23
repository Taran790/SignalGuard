FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1 PORT=7860 DATA_DIR=/data
WORKDIR /app
RUN useradd -m -u 1000 app && mkdir -p /data && chown app:app /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY checksums.json restore_models.py ./
COPY models/ ./models/
RUN python restore_models.py
COPY app.py inference.py ./
COPY dist/ ./dist/
EXPOSE 7860
CMD ["python","app.py"]
