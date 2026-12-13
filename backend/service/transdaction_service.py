from models.transaction import Transaction

class TransactionService:
    def __init__(self,db):
        self.db = db

    def get_transactionID(self,transaction_id):
        transaction = self.db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
        if not transaction:
            raise ValueError("İşlem yok")
        return transaction
    def get_transactions_wallet(self,wallet_id):
        transaction = self.db.query(Transaction).filter(Transaction.wallet_id == wallet_id).all()
        if not transaction:
            raise ValueError("İşlem yok")
        return transaction
    def get_transactions_type(self,transaction_type):
        transaction = self.db.query(Transaction).filter(Transaction.transaction_type == transaction_type).first()
        if not transaction:
            raise ValueError("İşlem bulunamadı")
        return transaction