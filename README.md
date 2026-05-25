# :robot: ELLM :brain:


dataeaze Enterprise Gen AI amd Foundation Models product suite


# Complieaze (ELLM) - Project Setup Guide

This guide helps you set up and run the ELLM application locally using `uv`.

## Prerequisites

Make sure the following are installed:

- Python `3.13`
- `uv`

If `uv` is not installed:

```bash
pip install uv
```

## Setup and Run

### 1. Clone the repository

```bash
git clone <url>
cd ellm
```

### 2. Switch to the `develop` branch

```bash
git switch develop
```

### 3. Install dependencies using `uv`

Run:

```bash
./ellm.sh uv-sync
```

This command will:

- Create a `.venv` directory
- Resolve and install dependencies from `pyproject.toml`

### 4. Activate the virtual environment

```bash
source .venv/bin/activate
```


[![Quick Application Walkthrough - 2:21 min](http://img.youtube.com/vi/hpxbbb8YUN0/0.jpg)](http://www.youtube.com/watch?v=hpxbbb8YUN0 "Quick Application Walkthrough - 2:21 min")
