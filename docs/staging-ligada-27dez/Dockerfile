FROM python:3.12-slim
RUN useradd -u 10001 -m aurion
WORKDIR /app
COPY app/ /app/
RUN chmod -R a+rX /app
USER aurion
ENV ALLOW_REAL_DATA=0 BILLING=off AURION_ENV=staging-privado PYTHONDONTWRITEBYTECODE=1
EXPOSE 8081
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8081/healthz',timeout=4)"
CMD ["python3","ligacao-tela-api-27dez/servidor.py"]
