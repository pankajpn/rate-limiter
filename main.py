import time

from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from naive_limiter import NaiveRateLimiter as ActiveLimiter
# from multi_strategy_limiter import MultiStrategyRateLimiter as ActiveLimiter

is_dsa_mode = False

app = FastAPI()
limiter = ActiveLimiter(capacity=5, window_seconds=10)


class ConfigUpdate(BaseModel):
    capacity: int
    window_seconds: int
    strategy: str = "sliding_window"


@app.post("/api/request")
def request(
    user_id: str = "demo_user",
    endpoint: str = "/api/standard",
    x_user_tier: str = Header(default="free"),
):
    original_capacity = limiter.capacity
    effective_capacity = original_capacity
    if x_user_tier == "pro":
        effective_capacity *= 3
    elif x_user_tier == "enterprise":
        effective_capacity *= 10

    if endpoint == "/api/heavy-computation":
        effective_capacity = max(1, effective_capacity // 3)

    tracking_key = f"{user_id}:{endpoint}:{x_user_tier}"
    limiter.capacity = effective_capacity
    try:
        allowed = limiter.allow_request(tracking_key)
    finally:
        limiter.capacity = original_capacity

    if allowed:
        return {
            "status": 200,
            "message": "OK",
            "tier": x_user_tier,
            "endpoint": endpoint,
        }
    return JSONResponse(
        status_code=429,
        content={
            "status": 429,
            "message": "Too Many Requests (Rate Limit Exceeded)",
        },
    )


@app.get("/api/status")
def status(
    user_id: str,
    endpoint: str,
    x_user_tier: str = Header(default="free"),
):
    tracking_key = f"{user_id}:{endpoint}:{x_user_tier}"
    if hasattr(limiter, "get_status"):
        return limiter.get_status(tracking_key)

    now = time.time()
    requests = limiter.requests.get(tracking_key, [])
    valid_requests = [
        timestamp
        for timestamp in requests
        if timestamp > now - limiter.window_seconds
    ]
    limiter.requests[tracking_key] = valid_requests
    return {
        "current_count": len(valid_requests),
        "capacity": limiter.capacity,
        "window_seconds": limiter.window_seconds,
        "strategy": "naive_list_scan",
        "details": [now - timestamp for timestamp in valid_requests],
    }


@app.post("/api/config")
def config(cfg: ConfigUpdate):
    if hasattr(limiter, "update_config"):
        limiter.update_config(cfg.capacity, cfg.window_seconds, cfg.strategy)
    else:
        limiter.capacity = cfg.capacity
        limiter.window_seconds = cfg.window_seconds
    return {
        "message": "Configuration updated successfully.",
        "capacity": cfg.capacity,
        "window_seconds": cfg.window_seconds,
        "strategy": cfg.strategy,
    }


@app.post("/api/reset")
def reset():
    if hasattr(limiter, "reset"):
        limiter.reset()
    else:
        limiter.requests.clear()
    return {"message": "Rate limiter reset successfully."}


@app.post("/api/benchmark")
def benchmark(num_requests: int = 5000):
    benchmark_limiter = ActiveLimiter(capacity=10000, window_seconds=60)
    start_time = time.perf_counter()
    for _ in range(num_requests):
        benchmark_limiter.allow_request("benchmark")
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    mode = (
        "Optimized DSA (Deque O(1))"
        if is_dsa_mode
        else "Non-DSA (Naive List-Scan O(N))"
    )
    return {
        "num_requests": num_requests,
        "execution_time_ms": round(elapsed_ms, 2),
        "mode": mode,
    }
