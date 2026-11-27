# Rate Limiter Gateway

A small FastAPI backend and Streamlit dashboard for experimenting with request rate limiting. The repository includes a deliberately simple list-scan implementation, a deque-based sliding-window reference, and a limiter with sliding-window, token-bucket, and fixed-window strategies.

## Components

- `main.py` — FastAPI gateway. It currently imports `NaiveRateLimiter` from `naive_limiter.py` as `ActiveLimiter`, with `is_dsa_mode = False`.
- `naive_limiter.py` — per-key timestamp lists. Every request scans the full list to discard expired timestamps, so checks are O(N) in the number of stored requests for that key.
- `sliding_window_core.py` — standalone sliding-window limiter using `defaultdict(deque)` and O(1) removal per expired timestamp.
- `multi_strategy_limiter.py` — implementation of sliding-window, token-bucket, and fixed-window strategies.
- `app.py` — Streamlit dashboard for configuring the backend, sending requests, viewing status, and running a benchmark.
- `requirements.txt` — Python dependencies.

## Requirements

Python 3.9 or newer is recommended. Install the dependencies with:

```bash
python -m pip install -r requirements.txt
```

## Run the application

Start the API in one terminal:

```bash
uvicorn main:app --reload
```

Start the dashboard in another terminal:

```bash
streamlit run app.py
```

The dashboard expects the API at `http://127.0.0.1:8000` by default. Set `API_BASE_URL` to use a different API host, for example:

```bash
API_BASE_URL=http://127.0.0.1:8000 streamlit run app.py
```

## API

- `POST /api/request` — checks a request. Query parameters: `user_id` (default `demo_user`) and `endpoint` (default `/api/standard`). Send the user tier in the `x-user-tier` header (`free`, `pro`, or `enterprise`). Pro gets three times the configured capacity; enterprise gets ten times. Requests to `/api/heavy-computation` use one third of the tier-adjusted capacity, rounded down with a minimum of one. A permitted request returns status 200; a rejected request returns status 429.
- `GET /api/status?user_id=...&endpoint=...` — reports usage for the matching user, endpoint, and `x-user-tier` header (defaults to `free`).
- `POST /api/config` — accepts JSON with `capacity`, `window_seconds`, and optional `strategy` (defaults to `sliding_window`).
- `POST /api/reset` — clears limiter state.
- `POST /api/benchmark?num_requests=5000` — times requests against a fresh limiter instance and returns the elapsed time in milliseconds and implementation mode.

## Choosing a limiter

The backend currently uses the naive list-scan implementation. To switch it to the multi-strategy implementation, edit the active import in `main.py` to import `MultiStrategyRateLimiter` as `ActiveLimiter`, uncomment the alternate import, and set `is_dsa_mode = True`. The config endpoint's `strategy` field selects a strategy only when the active limiter supports `update_config` (as `MultiStrategyRateLimiter` does). The standalone `PureSlidingWindowLimiter` is a reference implementation and is not wired into the API by default.

The dashboard's strategy selector offers `sliding_window`, `token_bucket`, and `fixed_window`. These options take effect when the multi-strategy limiter is active.
