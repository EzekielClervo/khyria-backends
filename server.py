#!/usr/bin/env python3
# server.py — KHYRIA Nocturne backend. Runs on Render free web service.
# One route: POST /api/worker/step. Returns one classified result per call.

import os, random, threading, time
from typing import Any
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from checker import GoogleChecker, InstagramChecker, pk_to_year

app = FastAPI(title="khyria-backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

google = GoogleChecker()
insta = InstagramChecker()
_step_lock = threading.Lock()


@app.get("/")
def root():
    return {"ok": True, "service": "khyria-nocturne-backend"}


@app.get("/api/health")
def health():
    return {"ok": True, "tl_ready": google.ensure_tl(attempts=1)}


@app.post("/api/worker/step")
def worker_step() -> dict[str, Any]:
    if not google.ensure_tl(attempts=2):
        return {"kind": "idle", "email": "", "reason": "tl_not_ready"}

    with _step_lock:
        user_id = random.randint(2500000000, 21254029834)
        user_data = insta.get_user_data(user_id)
        if not user_data:
            return {"kind": "idle", "email": "", "reason": "no_user"}

        username = user_data.get("username")
        if not username:
            return {"kind": "idle", "email": "", "reason": "no_username"}

        email = f"{username}@gmail.com"

        if not insta.check_email(email):
            return {"kind": "bad", "email": email}

        g = google.check_availability(email)
        if g != "good":
            return {"kind": "good", "email": email}

        return {
            "kind": "hit",
            "email": email,
            "username": username,
            "name": user_data.get("full_name", "") or "",
            "followers": user_data.get("follower_count") or 0,
            "posts": user_data.get("media_count") or 0,
            "year": pk_to_year(user_data.get("pk", 0)),
            "domain": "gmail.com",
        }


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)