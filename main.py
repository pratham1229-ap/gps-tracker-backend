from fastapi import FastAPI, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy import create_engine, text
from datetime import datetime
from auth import (hash_password, verify_password,
                  create_token, decode_token)

app = FastAPI()

DATABASE_URL = "postgresql://postgres:1229@localhost:5432/gpstracker"
engine = create_engine(DATABASE_URL)

app.mount("/static", StaticFiles(directory="static"), 
          name="static")

@app.get("/dashboard")
def dashboard():
    return FileResponse("static/index.html")

@app.get("/")
def home():
    return {"message": "GPS Tracker is alive"}

# ─── USER REGISTRATION ───────────────────────────

@app.post("/register")
def register(email: str, password: str):
    with engine.connect() as conn:

        # Check if email already exists
        existing = conn.execute(text("""
            SELECT email FROM users
            WHERE email = :email
        """), {"email": email}).fetchone()

        if existing:
            raise HTTPException(
                status_code=400,
                detail="Email already registered"
            )

        # Save new user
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

# ─── USER LOGIN ──────────────────────────────────

@app.post("/login")
def login(email: str, password: str):
    with engine.connect() as conn:

        # Find user
        user = conn.execute(text("""
            SELECT email, password FROM users
            WHERE email = :email
        """), {"email": email}).fetchone()

        if not user:
            raise HTTPException(
                status_code=400,
                detail="Email not found"
            )

        # Check password
        if not verify_password(password, user[1]):
            raise HTTPException(
                status_code=400,
                detail="Wrong password"
            )

    # Create and return token
    token = create_token(email)
    return {"token": token, "email": email}

# ─── LOCATION (protected) ────────────────────────

@app.post("/location")
def save_location(device_id: str,
                  latitude: float,
                  longitude: float,
                  token: str = Header(None)):
    email = decode_token(token)
    if not email:
        raise HTTPException(
            status_code=401,
            detail="Please login first"
        )

    with engine.connect() as conn:
        conn.execute(text("""
            INSERT INTO locations 
            (device_id, latitude, longitude, timestamp)
            VALUES 
            (:device_id, :latitude, :longitude, :timestamp)
        """), {
            "device_id": device_id,
            "latitude": latitude,
            "longitude": longitude,
            "timestamp": datetime.now()
        })
        conn.commit()
    return {"message": "Location saved",
            "device": device_id}

@app.get("/location")
def get_location(device_id: str,
                 token: str = Header(None)):
    email = decode_token(token)
    if not email:
        raise HTTPException(
            status_code=401,
            detail="Please login first"
        )

    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT latitude, longitude, timestamp
            FROM locations
            WHERE device_id = :device_id
            ORDER BY timestamp DESC
            LIMIT 1
        """), {"device_id": device_id})
        row = result.fetchone()

    if row:
        return {
            "latitude": row[0],
            "longitude": row[1],
            "timestamp": row[2]
        }
    return {"message": "Device not found"}

# ─── WIPE (protected) ────────────────────────────

@app.post("/wipe")
def trigger_wipe(device_id: str,
                 token: str = Header(None)):
    email = decode_token(token)
    if not email:
        raise HTTPException(
            status_code=401,
            detail="Please login first"
        )
    return {"message": "Wipe command sent",
            "device": device_id}

@app.get("/wipe/check")
def check_wipe(device_id: str):
    return {"wipe": False}

@app.post("/wipe/done")
def wipe_done(device_id: str):
    with engine.connect() as conn:
        conn.execute(text("""
            DELETE FROM locations
            WHERE device_id = :device_id
        """), {"device_id": device_id})
        conn.commit()
    return {"message": "Device wiped successfully"}