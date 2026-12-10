FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ENLACE_DATA=/data
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-spa tesseract-ocr-eng && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY servidor.py index.html catalogo_chile.csv CATALOGO_FUENTE.md ./
EXPOSE 8765
CMD ["sh","-c","exec python servidor.py --bind 0.0.0.0 --port ${PORT:-8765}"]
