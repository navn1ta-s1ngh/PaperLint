# Build context is the repo root (see docker-compose.yml) so this image
# can install packages/engine as a local editable dependency, matching
# spec §6: the API consumes the engine, never reimplements it.

FROM python:3.11-slim
WORKDIR /srv

COPY packages/engine /srv/packages/engine
COPY apps/api /srv/apps/api

RUN pip install --no-cache-dir -e /srv/packages/engine \
 && pip install --no-cache-dir -e /srv/apps/api

WORKDIR /srv/apps/api
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
