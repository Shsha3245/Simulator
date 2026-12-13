from sqlalchemy import Column,Float,DateTime,String,ForeignKey
from database.base import Base
from uuid import uuid4
from datetime import datetime

class Bet(Base):
    __tablename__ = "bet"
    bet_id = Column(String,primary_key = True, default=lambda:str(uuid4()))
    user_id = Column(String,ForeignKey("users.user_id"),nullable=False)
    bet_amount = Column(Float,nullable=False)
    game_type = Column(String,nullable=False)
    bet_choice = Column(String,nullable=False)
    result = Column(String,nullable=False)
    payout = Column(Float,nullable=False,default=0)
    created_at = Column(DateTime,default=datetime.utcnow)