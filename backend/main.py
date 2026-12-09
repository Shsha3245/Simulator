from database.base import Base
from database.database import engine

from models.user import User

Base.metadata.create_all(bind=engine)