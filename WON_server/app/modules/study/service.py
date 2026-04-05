from sqlalchemy.orm import Session
from fastapi import Depends
from app.db.database import get_db
from .repository import Repository

class Service:
    def __init__(self, db: Session = Depends(get_db)):
        self.repo = Repository(db)
