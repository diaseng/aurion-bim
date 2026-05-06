FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_SPACE_MODE=public_demo \
    AURION_DEMO_MODE=true \
    AURION_DISABLE_PRIVATE_ENGINES=true \
    AURION_LEGAL_REPO=https://gitlab.com/engcleber10/aurion-bim-legal

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 7860

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
