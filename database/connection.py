import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = os.getenv("DATA_DIR", "./data")
DB_DIR = os.getenv("DB_DIR", "./data/db")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./data/uploads")
EXPORT_DIR = os.getenv("EXPORT_DIR", "./data/exports")

for d in [DATA_DIR, DB_DIR, UPLOAD_DIR, EXPORT_DIR]:
    os.makedirs(d, exist_ok=True)

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_DIR}/aegis.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
