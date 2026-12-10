from sqlalchemy import Column,Float,DateTime,String,ForeignKey
from database.base import Base
from uuid import uuid4
from datetime import datetime

class Transaction(Base):
    __tablename__ = "transaction"
    transaction_id = Column(String,primary_key=True,default=lambda:str(uuid4()))
    wallet_id = Column(String,ForeignKey("wallet.wallet_id"),nullable = False)
    amount = Column(Float,nullable=False)
    transaction_type = Column(String,nullable=False)
    created_at = Column(DateTime,default=datetime.utcnow)
