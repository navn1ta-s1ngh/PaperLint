# Build context is the repo root (see docker-compose.yml). Installs the
# engine as a local editable dependency plus the worker's own thin
# requirements -- no FastAPI, no apps/api code (spec §6.3).

FROM python:3.11-slim
WORKDIR /srv

COPY packages/engine /srv/packages/engine
COPY worker /srv/worker

RUN pip install --no-cache-dir -e /srv/packages/engine \
 && pip install --no-cache-dir -r /srv/worker/requirements.txt

WORKDIR /srv
CMD ["celery", "-A", "worker.celery_app", "worker", "--loglevel=INFO"]
