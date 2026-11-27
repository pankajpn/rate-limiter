import os
import time
import uuid

import requests
import streamlit as st


API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
API_URL = f"{API_BASE}/api/request"
STATUS_URL = f"{API_BASE}/api/status"
CONFIG_URL = f"{API_BASE}/api/config"
RESET_URL = f"{API_BASE}/api/reset"
BENCHMARK_URL = f"{API_BASE}/api/benchmark"

st.set_page_config(
    page_title="Multi-Strategy Rate Limiter",
    page_icon="⚡",
    layout="centered",
)

if "user_id" not in st.session_state:
    st.session_state.user_id = str(uuid.uuid4())[:8]

user_id = st.session_state.user_id

st.title("⚡ Multi-Strategy Rate Limiter")
st.caption("A gateway dashboard for exploring and benchmarking rate-limiting strategies.")

with st.sidebar:
    st.header("⚙️ Gateway Configuration")
    strategy = st.selectbox(
        "Strategy",
        ["sliding_window", "token_bucket", "fixed_window"],
    )
    capacity = st.slider("Capacity", min_value=1, max_value=30, value=5)
    window_seconds = st.slider("Window seconds", min_value=1, max_value=60, value=10)
    st.caption(f"Session ID: {user_id}")

    if st.button("Apply Config"):
        try:
            response = requests.post(
                CONFIG_URL,
                json={
                    "capacity": capacity,
                    "window_seconds": window_seconds,
                    "strategy": strategy,
                },
            )
            response.raise_for_status()
            st.success("Configuration applied.")
        except requests.exceptions.ConnectionError:
            st.error("Backend is offline. Start it with `uvicorn` and try again.")

    if st.button("Reset All Limits"):
        try:
            response = requests.post(RESET_URL)
            response.raise_for_status()
            st.success("All limits reset.")
        except requests.exceptions.ConnectionError:
            st.error("Backend is offline. Start it with `uvicorn` and try again.")

user_col, endpoint_col = st.columns(2)
with user_col:
    tier = st.selectbox("User tier", ["free", "pro", "enterprise"])
with endpoint_col:
    endpoint = st.selectbox("Target endpoint", ["/api/standard", "/api/heavy-computation"])


def fire_request():
    headers = {"x-user-tier": tier}
    params = {"user_id": user_id, "endpoint": endpoint}
    try:
        response = requests.post(API_URL, headers=headers, params=params)
        if response.status_code == 200:
            st.toast("✅ Request allowed", icon="✅")
        elif response.status_code == 429:
            st.toast("🚫 Rate limit exceeded", icon="🚫")
        else:
            st.toast(f"Request returned status {response.status_code}", icon="⚠️")
    except requests.exceptions.ConnectionError:
        st.error("Backend is offline. Start it with `uvicorn` and try again.")


single_col, burst_col = st.columns(2)
with single_col:
    if st.button("📤 Send Single Request"):
        fire_request()
with burst_col:
    if st.button("💥 Burst Test (10 requests)"):
        for request_number in range(10):
            fire_request()
            if request_number < 9:
                time.sleep(0.02)

st.subheader("Live Status")
try:
    status_response = requests.get(
        STATUS_URL,
        params={"user_id": user_id, "endpoint": endpoint, "tier": tier},
    )
    status_response.raise_for_status()
    status = status_response.json()
    current_strategy = status.get("strategy", strategy)
    st.subheader(current_strategy.replace("_", " ").title())

    usage_col, capacity_col, window_col = st.columns(3)
    usage_col.metric("Current usage", status.get("current_usage", 0))
    capacity_col.metric("Capacity", status.get("capacity", capacity))
    window_col.metric("Window span (seconds)", status.get("window_seconds", window_seconds))
    st.info(status.get("details", "No engine details available."))
except (requests.exceptions.ConnectionError, requests.exceptions.RequestException, ValueError):
    st.warning("Unable to load live status. Check that the backend is running and try again.")

st.subheader("Performance Lab")
st.caption("This test runs against the currently active backend module.")
num_requests = st.slider(
    "Request count",
    min_value=1000,
    max_value=10000,
    step=1000,
    value=5000,
)

if st.button("🚀 Run Active Module Test"):
    try:
        with st.spinner("Running benchmark..."):
            benchmark_response = requests.post(
                BENCHMARK_URL,
                json={"num_requests": num_requests},
            )
            benchmark_response.raise_for_status()
            benchmark = benchmark_response.json()

        mode = benchmark.get("mode", "Active Module")
        st.metric(mode, benchmark.get("execution_time_ms", "N/A"))
        if "DSA" in mode:
            st.success("The DSA implementation uses an O(1) deque for fast rate-limit checks.")
        else:
            st.warning("This implementation uses an O(N) list scan, which slows down as requests grow.")
    except requests.exceptions.ConnectionError:
        st.error("Backend is offline. Start it with `uvicorn` and try again.")
