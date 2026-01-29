from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from jose import jwt, JWTError
import sqlite3

from security import hash_password, verify_password
from auth import create_access_token, SECRET_KEY, ALGORITHM

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

conn = sqlite3.connect("users.db", check_same_thread=False)
cursor = conn.cursor()

class Signup(BaseModel):
    email: str
    password: str
    role: str = "user"

class Login(BaseModel):
    email: str
    password: str

def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.post("/signup")
def signup(data: Signup):
    hashed = hash_password(data.password)
    try:
        cursor.execute(
            "INSERT INTO users (email, password, role) VALUES (?, ?, ?)",
            (data.email, hashed, data.role)
        )
        conn.commit()
        return {"message": "Signup successful"}
    except:
        raise HTTPException(status_code=400, detail="User already exists")

@app.post("/login")
def login(data: Login):
    cursor.execute("SELECT password, role FROM users WHERE email=?", (data.email,))
    user = cursor.fetchone()

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    if not verify_password(data.password, user[0]):
        raise HTTPException(status_code=401, detail="Wrong password")

    token = create_access_token({"sub": data.email, "role": user[1]})

    return {
        "access_token": token,
        "token_type": "bearer"
    }

@app.get("/admin")
def admin(user=Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return {"message": "Welcome Admin"}

@app.get("/profile")
def profile(user=Depends(get_current_user)):
    return {"email": user["sub"], "role": user["role"]}
