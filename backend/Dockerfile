FROM python:3.11.9-slim-bookworm
WORKDIR /workspace
COPY backend/requirements.txt /tmp/backend-requirements.txt
COPY requirements.runtime.txt .
COPY backend/requirements.lock.txt /tmp/backend-lock.txt
RUN pip install --no-cache-dir -r /tmp/backend-requirements.txt -r requirements.runtime.txt -c /tmp/backend-lock.txt
COPY shared shared
COPY backend backend
ENV PROJECT_ROOT=/workspace PYTHONPATH=/workspace
EXPOSE 8000
CMD ["uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8000"]

