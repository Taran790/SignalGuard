FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1 PORT=10000 DATA_DIR=/data
WORKDIR /app
RUN useradd -m -u 1000 app && mkdir -p /data && chown app:app /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py inference.py ./
COPY dist/ ./dist/
EXPOSE 10000
CMD ["python","app.py"]
