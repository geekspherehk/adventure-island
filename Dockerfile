FROM python:3.11-slim

WORKDIR /app

# 仅拷贝运行时需要的目录（零依赖，无需 pip install）
COPY app/ ./app/
COPY knowledge_base/ ./knowledge_base/

ENV PORT=8000
EXPOSE 8000

CMD ["python", "app/server.py"]
