# PaperLint API

FastAPI backend: auth, persistence, presigned uploads, synchronous
analysis (Phase 3). See `../../docs/API_CONTRACT.md` for the wire
contract and `../../ARCHITECTURE.md` for the full rationale.

## Local dependencies

From the repo root:

```bash
docker compose up -d postgres minio
```

(`redis`/`worker`/`web` in the same `docker-compose.yml` aren't needed
for this phase -- Celery/Redis wiring is Phase 4.)

## Running the API

```bash
uv sync --all-packages --all-extras   # from the repo root, once
cd apps/api
cp ../../.env.example ../../.env      # then edit as needed
python -m alembic upgrade head
uvicorn app.main:app --reload
```

`GET /health` should return `{"status": "ok"}`; every other route lives
under `/api/v1` (see `docs/API_CONTRACT.md`).

## Migrations

```bash
python -m alembic upgrade head       # apply
python -m alembic downgrade base     # roll back everything
python -m alembic revision -m "..."  # new migration (hand-write the
                                      # upgrade/downgrade -- see
                                      # migrations/versions/0001_initial_schema.py's
                                      # own docstring for why this repo
                                      # doesn't rely on --autogenerate)
```

## Tests

```bash
pytest tests/ -q
```

No external services required: the suite runs against an in-memory
SQLite database and an in-process S3-compatible server
(`moto.server.ThreadedMotoServer`) standing in for Postgres/MinIO. See
`tests/conftest.py`'s module docstring for exactly why, and the Phase 3
report for the full account of what that trades away.
