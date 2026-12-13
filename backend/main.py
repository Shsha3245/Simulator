from database.base import Base
from database.databse import engine
from models.transaction import Transaction
from models.wallet import Wallet
from models.user import User

Base.metadata.create_all(bind=engine)