"""LOCAL DEVELOPMENT ONLY: a tiny stand-in for Supabase Auth and Storage.

It lets the whole application run on one machine with no cloud account. It is not secure
and is never used in production.
"""
import hashlib
import os
import time
import uuid
from pathlib import Path

import jwt
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy import text

from app.config import BACKEND_DIR, get_settings
from app.database import get_engine

STORE: Path = BACKEND_DIR / "dev_storage"
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def password_hash(value: str) -> str:
    return hashlib.sha256(("dev:" + value).encode()).hexdigest()


def one(sql: str, **params):
    with get_engine().begin() as c:
        return c.execute(text(sql), params).mappings().first()


def session(user) -> dict:
    s = get_settings()
    now = int(time.time())
    token = jwt.encode({"sub": str(user["id"]), "aud": "authenticated", "iss": f"{s.supabase_url}/auth/v1",
                        "exp": now + 3600, "aal": "aal1", "email": user["email"]},
                       s.supabase_jwt_secret, algorithm="HS256")
    return {"access_token": token, "refresh_token": str(user["id"]), "expires_in": 3600,
            "user": {"id": str(user["id"]), "email": user["email"], "factors": []}}


def bearer_user(request: Request):
    s = get_settings()
    try:
        claims = jwt.decode(request.headers["authorization"].split()[1], s.supabase_jwt_secret,
                            algorithms=["HS256"], audience="authenticated")
    except Exception:
        raise HTTPException(401, "bad token")
    return one("SELECT * FROM auth.users WHERE id = :i", i=claims["sub"])


@app.post("/auth/v1/token")
async def token(grant_type: str, request: Request):
    body = await request.json()
    if grant_type == "refresh_token":
        user = one("SELECT * FROM auth.users WHERE id = :i", i=body["refresh_token"])
    else:
        user = one("SELECT * FROM auth.users WHERE email = :e", e=body["email"].lower())
        if not user or user["encrypted_password"] != password_hash(body["password"]):
            user = None
        elif not user["email_confirmed_at"]:
            return Response('{"msg":"Email not confirmed"}', 400, media_type="application/json")
    if not user:
        return Response('{"msg":"Invalid login credentials"}', 400, media_type="application/json")
    return session(user)


@app.post("/auth/v1/logout", status_code=204)
def logout():
    return Response(status_code=204)


@app.get("/auth/v1/user")
def user(request: Request):
    u = bearer_user(request)
    return {"id": str(u["id"]), "email": u["email"], "factors": []}


@app.post("/auth/v1/admin/generate_link")
async def generate_link(request: Request):
    body = await request.json()
    if one("SELECT 1 FROM auth.users WHERE email = :e", e=body["email"]):
        return Response('{"msg":"User already registered"}', 422, media_type="application/json")
    row = one("INSERT INTO auth.users(email, encrypted_password) VALUES (:e, :p) RETURNING id",
              e=body["email"], p=password_hash(body["password"]))
    return {"id": str(row["id"]), "email": body["email"],
            "action_link": f"{get_settings().supabase_url}/auth/v1/verify?u={row['id']}&to={body['redirect_to']}"}


@app.get("/auth/v1/verify")
def verify(u: uuid.UUID, to: str):
    one("UPDATE auth.users SET email_confirmed_at = now() WHERE id = :i RETURNING id", i=u)
    return RedirectResponse(to if to.startswith(get_settings().frontend_url) else get_settings().frontend_url)


@app.get("/auth/v1/admin/users/{user_id}")
def get_user(user_id: uuid.UUID):
    row = one("SELECT email_confirmed_at FROM auth.users WHERE id = :i", i=user_id)
    if not row:
        raise HTTPException(404)
    return {"id": str(user_id), "email_confirmed_at": row["email_confirmed_at"]}


@app.delete("/auth/v1/admin/users/{user_id}")
def delete_user(user_id: uuid.UUID):
    one("DELETE FROM auth.users WHERE id = :i RETURNING id", i=user_id)
    return {}


def local(bucket: str, path: str) -> Path:
    target = (STORE / bucket / path).resolve()
    if not target.is_relative_to(STORE.resolve()):
        raise HTTPException(400)
    return target


@app.post("/storage/v1/object/sign/{bucket}")
async def sign(bucket: str, request: Request):
    paths = (await request.json())["paths"]
    return [{"path": p, "signedURL": f"/object/public/{bucket}/{p}"} for p in paths]


@app.post("/storage/v1/object/{bucket}/{path:path}")
async def upload(bucket: str, path: str, request: Request):
    target = local(bucket, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(await request.body())
    return {"Key": path}


@app.delete("/storage/v1/object/{bucket}/{path:path}")
def remove(bucket: str, path: str):
    local(bucket, path).unlink(missing_ok=True)
    return {}


@app.get("/storage/v1/object/public/{bucket}/{path:path}")
def read(bucket: str, path: str):
    target = local(bucket, path)
    if not target.is_file():
        raise HTTPException(404)
    return Response(target.read_bytes(), media_type="image/webp")
