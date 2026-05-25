# Complieaze Colleague Setup Guide

This guide is for a teammate who needs to set up the project locally in a way similar to the current working setup.

## 1. What They Need Before Starting

- Git access to this repository
- Python 3.13 for the current `uv` flow
- `uv` installed
- Node.js and npm
- Access to the required config values and secrets
- Access to the databases and cloud services used by the project

If `uv` is not installed:

```bash
pip install uv
```

## 2. Clone the Repo

```bash
git clone <repo-url>
cd complieaze-develop
```

If your team uses a shared branch flow, switch to the right branch after cloning.

## 3. Install Python Dependencies

The repo already supports `uv` through [ellm.sh](/Users/aaryankaurwar/Downloads/complieaze-develop/ellm.sh).

Run:

```bash
./ellm.sh uv-sync
```

Then activate the environment:

```bash
source .venv/bin/activate
```

## 4. Install Frontend Dependencies

The backend can run without rebuilding the frontend every time, but for a full local setup the teammate should also install frontend packages.

```bash
cd frontend
npm install
cd ..
```

If they need a production build:

```bash
cd frontend
npm run build
cd ..
```

## 5. Config Files They Need

The current local setup uses these files:

- [config_2/azure_config.toml](/Users/aaryankaurwar/Downloads/complieaze-develop/config_2/azure_config.toml)
- [config_2/.secrets.toml](/Users/aaryankaurwar/Downloads/complieaze-develop/config_2/.secrets.toml)
- regulator config files like [config_2/irdai.toml](/Users/aaryankaurwar/Downloads/complieaze-develop/config_2/irdai.toml)

Important: do not hand over real secrets in a document or commit them to git. Share them securely.

### Minimum things they should confirm in config

- `DOMAIN`
- database URLs and credentials
- Azure/OpenAI/Search keys
- graph DB settings
- SMTP settings if email features are needed
- regulator-specific settings in the chosen pipeline config

## 6. Files That Hardcode Local Config Paths

The current backend entrypoints point to `config_2` files directly:

- [wsgi.py](/Users/aaryankaurwar/Downloads/complieaze-develop/wsgi.py)
- [src/complieaze_uv_webapp.py](/Users/aaryankaurwar/Downloads/complieaze-develop/src/complieaze_uv_webapp.py)

Before your colleague runs the backend, they should confirm those paths are valid on their machine.

Current pattern:

- config file: `/Users/aaryankaurwar/Downloads/complieaze-develop/config_2/azure_config.toml`
- secret file: `/Users/aaryankaurwar/Downloads/complieaze-develop/config_2/.secrets.toml`

They will likely need to replace `/Users/aaryankaurwar/...` with their own local repo path.

## 7. Start the Backend

The current repo helper uses port `5050`.

Recommended command:

```bash
cd /path/to/complieaze-develop
source .venv/bin/activate
./ellm.sh backend-start
```

If they want to run Gunicorn directly:

```bash
cd /path/to/complieaze-develop
source .venv/bin/activate
gunicorn --bind 0.0.0.0:5050 -w 1 --timeout 60000 wsgi:flask_app
```

To verify the backend is listening:

```bash
lsof -nP -iTCP:5050 -sTCP:LISTEN
```

## 8. Run the Data Pipeline

Important: the pipeline script lives inside `src/`.

From the project root:

```bash
python3 src/complieaze_data_ingestion.py -c /path/to/complieaze-develop/config_2/irdai.toml -t pull_data
```

Or from inside `src`:

```bash
cd src
python3 complieaze_data_ingestion.py -c /path/to/complieaze-develop/config_2/irdai.toml -t pull_data
```

Common mistake:

```bash
python3 complieaze_data_ingestion.py ...
```

This fails from the repo root because the file is not at the root level.

## 9. Email Setup

Invitation email and SMTP-based email features depend on SMTP config being present in the loaded config.

The email-related settings currently exist in [config_2/azure_config.toml](/Users/aaryankaurwar/Downloads/complieaze-develop/config_2/azure_config.toml) under:

- `[SMTP]`
- `[USAGE_REPORT_EMAIL]`

If a teammate creates a config object from only a regulator file like `irdai.toml`, SMTP values may be missing. In that case they need either:

- a merged config that includes `azure_config.toml` and `.secrets.toml`, or
- the SMTP values copied into the config they are loading

## 10. Recommended First Validation Steps

Ask your teammate to verify the setup in this order:

1. Activate the virtual environment.
2. Confirm Python can import the project.
3. Start the backend on port `5050`.
4. Confirm `http://localhost:5050` is reachable.
5. Run one small pipeline command such as `pull_data`.
6. Confirm the chosen config file path is correct.
7. Test one email function only after SMTP config is confirmed.

## 11. Common Issues They Are Likely To Hit

### Wrong file path for pipeline entrypoint

Symptom:

```bash
python3 complieaze_data_ingestion.py ...
```

Error:

`No such file or directory`

Fix:

Use [src/complieaze_data_ingestion.py](/Users/aaryankaurwar/Downloads/complieaze-develop/src/complieaze_data_ingestion.py) instead.

### Backend port mismatch

The backend is currently expected on port `5050`, not `5000`.

Check:

- [ellm.sh](/Users/aaryankaurwar/Downloads/complieaze-develop/ellm.sh)
- [wsgi.py](/Users/aaryankaurwar/Downloads/complieaze-develop/wsgi.py)
- [src/complieaze_uv_webapp.py](/Users/aaryankaurwar/Downloads/complieaze-develop/src/complieaze_uv_webapp.py)
- active config values in [config_2/azure_config.toml](/Users/aaryankaurwar/Downloads/complieaze-develop/config_2/azure_config.toml)

### Startup appears to hang

The backend startup performs service validation. If your teammate gets stuck during startup, the likely areas are:

- embedding service validation
- vector DB validation
- graph DB validation

If the backend binds to port `5050` but exits afterward, the issue is usually service validation rather than Gunicorn itself.

### SMTP host not configured

Symptom:

`SMTP host is not configured`

Fix:

Make sure the config object includes `[SMTP]` values from [config_2/azure_config.toml](/Users/aaryankaurwar/Downloads/complieaze-develop/config_2/azure_config.toml).

### Frontend dependency issues

If the frontend complains that a package cannot be resolved, run:

```bash
cd frontend
npm install
```

If a package is still missing, verify it is listed in `frontend/package.json`.

## 12. A Good Handoff Approach

The easiest way to onboard a colleague is:

1. Share this document.
2. Share the required secrets securely.
3. Sit with them for the first backend start.
4. Let them run one successful pipeline command themselves.
5. Update this guide with any new issue they hit.

## 13. Quick Start Command Set

If your teammate already has the right config and secrets, this is the shortest working flow:

```bash
cd /path/to/complieaze-develop
./ellm.sh uv-sync
source .venv/bin/activate
cd frontend && npm install && cd ..
./ellm.sh backend-start
python3 src/complieaze_data_ingestion.py -c /path/to/complieaze-develop/config_2/irdai.toml -t pull_data
```
