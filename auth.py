from jose import jwt
from datetime import datetime, timedelta
import hashlib

SECRET_KEY = "gpstracker_secret_key_2026"
ALGORITHM = "HS256"

def hash_password(password: str):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain_password: str,
                    hashed_password: str):
    return hash_password(plain_password) == hashed_password

def create_token(email: str):
    data = {
        "email": email,
        "expires": str(datetime.now() +
                      timedelta(hours=24))
    }
    return jwt.encode(data, SECRET_KEY,
                     algorithm=ALGORITHM)

def decode_token(token: str):
    try:
        data = jwt.decode(token, SECRET_KEY,
                         algorithms=[ALGORITHM])
        return data["email"]
    except:
        return None