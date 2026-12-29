FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.cache/huggingface \
    REFLEX_ENV=prod

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl unzip git libglib2.0-0 libgl1 caddy \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN python3 -c 'from transformers import AutoImageProcessor, AutoModelForImageClassification; [ (AutoImageProcessor.from_pretrained(m), AutoModelForImageClassification.from_pretrained(m)) for m in ("haywoodsloan/ai-image-detector-deploy", "smogy/SMOGY-Ai-images-detector", "Ateeqq/ai-vs-human-image-detector") ]'

COPY . .

RUN mkdir -p /app/uploaded_files/forensic_runs && reflex init

EXPOSE 7860

CMD ["sh", "-c", "caddy start --config /app/Caddyfile && reflex run --env prod --frontend-port 3000 --backend-port 8000 --backend-host 0.0.0.0"]
