from sqlalchemy import Column, String
from database.base import Base
from uuid import uuid4

class User(Base):
    __tablename__ = "users"
    user_id = Column(String,primary_key = True, default = lambda:str(uuid4()))
    username = Column(String(50),unique = True, nullable = False,index=True)
    email = Column(String(255),unique=True,nullable=False,index =True)
    hashed_password = Column(String(255),nullable=False)