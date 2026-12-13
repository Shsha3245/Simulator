from models.wallet import Wallet
from models.user import User
from models.transaction import Transaction

class WalletService:
    def __init__(self,db):
        self.db = db

    def create_wallet(self,user_id):
        user = self.db.query(User).filter(User.user_id == user_id).first()
        if not user:
            raise ValueError("Kullanıcı kayıdı yok")
        wallet = self.db.query(Wallet).filter(Wallet.user_id == user_id).first()
        if wallet:
            raise ValueError("Cüzdan var")
        new_wallet = Wallet(user_id=user_id,balance=0)
        self.db.add(new_wallet)
        self.db.commit()
        self.db.refresh(new_wallet)
        return new_wallet

    def deposit(self,wallet_id,amount):
        if amount <0:
            raise ValueError("Geçersiz yatırım ")
        wallet = self.db.query(Wallet).filter(Wallet.wallet_id == wallet_id).first()
        if not wallet:
            raise ValueError("Cüzdan yok")
        wallet.balance = wallet.balance + amount
        transaction = Transaction(wallet_id=wallet_id,transaction_type="deposit",amount=amount)
        self.db.add(transaction)
        self.db.add(wallet)
        self.db.commit()
        self.db.refresh(wallet)
        self.db.refresh(transaction)
        return wallet,transaction

    def withdraw(self,wallet_id,amount):
        wallet = self.db.query(Wallet).filter(Wallet.wallet_id == wallet_id).first()
        if not wallet:
            raise ValueError("Cüzdan yok")
        if amount <= 0:
            raise ValueError("Geçersiz seçim")
        if amount > wallet.balance:
            raise ValueError("Yetersiz bakiye")
        wallet.balance = wallet.balance - amount
        transaction =Transaction(wallet_id=wallet_id,transaction_type="withdraw",amount=amount)
        self.db.add(transaction)
        self.db.add(wallet)
        self.db.commit()
        self.db.refresh(transaction)
        self.db.refresh(wallet)
        return wallet,transaction

    def get_balance(self,wallet_id):
        wallet = self.db.query(Wallet).filter(Wallet.wallet_id == wallet_id).first()
        if not wallet:
            raise ValueError("Cüzdan yok")
        return wallet.balance