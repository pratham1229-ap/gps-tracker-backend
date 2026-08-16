from fastapi import FastAPI, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from datetime import datetime
from auth import (hash_password, verify_password,
                  create_token, decode_token)
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:1229@localhost:5432/gpstracker"
)
engine = create_engine(DATABASE_URL)

def create_tables():
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email VARCHAR(100) UNIQUE,
                password VARCHAR(200),
                created_on TIMESTAMP
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS locations (
                device_id VARCHAR(50),
                latitude FLOAT,
                longitude FLOAT,
                timestamp TIMESTAMP
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS devices (
                device_id VARCHAR(50),
                owner_email VARCHAR(100),
                created_on DATE
            )
        """))
        conn.commit()
        print("Tables created successfully")

create_tables()

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/dashboard")
def dashboard():
    return FileResponse("static/index.html")

@app.get("/")
def home():
    return {"message": "GPS Tracker is alive"}

# ── REGISTER ──────────────────────────────────────
@app.post("/register")
def register(email: str, password: str):
    with engine.connect() as conn:
        existing = conn.execute(text("""
            SELECT email FROM users WHERE email = :email
        """), {"email": email}).fetchone()
        if existing:
            raise HTTPException(status_code=400,
                detail="Email already registered")
        conn.execute(text("""
            INSERT INTO users (email, password, created_on)
            VALUES (:email, :password, :created_on)
        """), {
            "email": email,
            "password": hash_password(password),
            "created_on": datetime.now()
        })
        conn.commit()
    return {"message": "Account created successfully"}

# ── LOGIN ─────────────────────────────────────────
@app.post("/login")
def login(email: str, password: str):
    with engine.connect() as conn:
        user = conn.execute(text("""
            SELECT email, password FROM users
            WHERE email = :email
        """), {"email": email}).fetchone()
        if not user:
            raise HTTPException(status_code=400,
                detail="Email not found")
        if not verify_password(password, user[1]):
            raise HTTPException(status_code=400,
                detail="Wrong password")
    token = create_token(email)
    return {"token": token, "email": email}

# ── LOCATION ──────────────────────────────────────
@app.post("/location")
def save_location(device_id: str, latitude: float,
                  longitude: float, token: str = Header(None)):
    email = decode_token(token)
    if not email:
        raise HTTPException(status_code=401,
            detail="Please login first")
    with engine.connect() as conn:
        conn.execute(text("""
            INSERT INTO locations
            (device_id, latitude, longitude, timestamp)
            VALUES (:device_id, :latitude, :longitude, :timestamp)
        """), {
            "device_id": device_id,
            "latitude": latitude,
            "longitude": longitude,
            "timestamp": datetime.now()
        })
        conn.commit()
    return {"message": "Location saved", "device": device_id}

@app.get("/location")
def get_location(device_id: str, token: str = Header(None)):
    email = decode_token(token)
    if not email:
        raise HTTPException(status_code=401,
            detail="Please login first")
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT latitude, longitude, timestamp
            FROM locations
            WHERE device_id = :device_id
            ORDER BY timestamp DESC LIMIT 1
        """), {"device_id": device_id})
        row = result.fetchone()
    if row:
        return {"latitude": row[0], "longitude": row[1],
                "timestamp": row[2]}
    return {"message": "Device not found"}

# ── WIPE ──────────────────────────────────────────
@app.post("/wipe")
def trigger_wipe(device_id: str, token: str = Header(None)):
    email = decode_token(token)
    if not email:
        raise HTTPException(status_code=401,
            detail="Please login first")
    return {"message": "Wipe command sent", "device": device_id}

@app.get("/wipe/check")
def check_wipe(device_id: str):
    return {"wipe": False}

@app.post("/wipe/done")
def wipe_done(device_id: str):
    with engine.connect() as conn:
        conn.execute(text("""
            DELETE FROM locations WHERE device_id = :device_id
        """), {"device_id": device_id})
        conn.commit()
    return {"message": "Device wiped successfully"}
