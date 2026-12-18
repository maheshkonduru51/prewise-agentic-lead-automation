"""Production operator access through Supabase Auth."""
import os
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException


def production():
    return os.getenv("VERCEL") == "1" or os.getenv("PREWISE_ENV", "").lower() in {"prod", "production"}


def auth_config():
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    parsed = urlparse(url)
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
    operators = {v.strip() for v in os.getenv("OPERATOR_USER_IDS", "").split(",") if v.strip()}
    if parsed.scheme != "https" or not parsed.hostname or not parsed.hostname.endswith(".supabase.co") or not key or not operators:
        raise HTTPException(503, "Operator authentication is not configured")
    return url, key, operators


def auth_request(method, path, token=None, data=None):
    url, key, _ = auth_config()
    headers = {"apikey": key}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = httpx.request(method, url + "/auth/v1/" + path, headers=headers, json=data, timeout=8, follow_redirects=False)
    except httpx.HTTPError:
        raise HTTPException(503, "Authentication service unavailable") from None
    if response.status_code == 204:
        return {}
    if response.status_code != 200:
        raise HTTPException(401, "Authentication required")
    try:
        return response.json()
    except ValueError:
        raise HTTPException(503, "Authentication service unavailable") from None


def verify_operator(token):
    if not token:
        raise HTTPException(401, "Authentication required")
    _, _, operators = auth_config()
    user = auth_request("GET", "user", token=token)
    if user.get("id") not in operators or user.get("is_anonymous") or not user.get("email_confirmed_at"):
        raise HTTPException(403, "Operator access denied")
    return user


def login(email, password):
    result = auth_request("POST", "token?grant_type=password", data={"email": email, "password": password})
    token = result.get("access_token", "")
    verify_operator(token)
    return {"access_token": token, "expires_in": result.get("expires_in", 3600)}
