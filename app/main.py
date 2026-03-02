from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.api.routes import router
from app.core.config import ALLOWED_ORIGINS

app = FastAPI(title="Real Estate Bots Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)

app.include_router(router)

@app.get("/health")
def health():
    return {"ok": True}

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")