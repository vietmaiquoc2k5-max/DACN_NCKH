FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OPENCV_VIDEOIO_PRIORITY_MSMF=0

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 libgomp1 ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-onnx.txt ./
ARG FIREWATCH_TORCH_INDEX_URL=https://download.pytorch.org/whl/cpu
RUN python -m pip install --no-cache-dir --index-url "$FIREWATCH_TORCH_INDEX_URL" torch torchvision \
    && python -m pip install --no-cache-dir -r requirements.txt -r requirements-onnx.txt \
    && python -m pip check
COPY src ./src
COPY alert_manager.py ./alert_manager.py
COPY alarm.wav ./alarm.wav
COPY web_app.py ./web_app.py

RUN mkdir -p /data /app/alerts
EXPOSE 8000 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
  CMD ["python", "-c", "import json, sys, urllib.request; response = json.load(urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)); sys.exit(response.get('status') != 'ok')"]

CMD ["streamlit", "run", "web_app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
