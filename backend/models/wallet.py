from sqlalchemy import Column,String,ForeignKey,Float
from database.base import Base
from uuid import uuid4


class Wallet(Base):
    __tablename__ = "wallet"
    wallet_id = Column(String,primary_key=True,default=lambda:str(uuid4()))
    user_id = Column(String,ForeignKey("users.user_id"),nullable=False)
    balance = Column(Float,default=0)