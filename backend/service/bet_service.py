from models.bet import Bet
from models.wallet import Wallet
from models.user import User
from models.transaction import Transaction
class BetService:
    def __init__(self,db,wallet_service):
        self.db = db
        self.wallet_service = wallet_service

    def create_bet(self,user_id,game_type,wallet_id,bet_amount,bet_choice):
        user = self.db.query(User).filter(User.user_id == user_id).first()
        if not user:
            raise ValueError("Kullanıcı yok")
        wallet = self.db.query(Wallet).filter(
            Wallet.wallet_id == wallet_id,
            Wallet.user_id == user_id
        ).first()
        if not wallet:
            raise ValueError("Cüzdan yok")
        if bet_amount <=0:
            raise ValueError("Geçersiz seçim")
        if wallet.balance < bet_amount:
            raise ValueError("Yetersiz bakiye")
        wallet.balance -= bet_amount

        transaction = Transaction(wallet_id=wallet_id,transaction_type = "bet",amount=bet_amount)
        bet = Bet(
            user_id = user_id,
            bet_amount=bet_amount,
            game_type=game_type,
            bet_choice=bet_choice,
            result="pending",
            payout=0
        )
        self.db.add(transaction)
        self.db.add(bet)
        self.db.flush()
        self.db.refresh(transaction)
        self.db.refresh(bet)
        return bet

    def settle_bet(self,bet_id,result,payout):
        bet = self.db.query(Bet).filter(Bet.bet_id == bet_id).first()
        if not bet:
            raise ValueError("Bulunamadı")
        if bet.result != "pending":
            raise ValueError("Sonuçlandırılmış")
        if payout < 0:
            raise ValueError("Negatif ")
        if result not in ("won","lost"):
            raise ValueError("Geçersiz sonuç")
        if result == "lost" and payout !=0:
            raise ValueError("kaybedilen bahise ödeme yapılmaz")
        if result == "won" and payout <=0:
            raise ValueError("pozitif lazım")
        wallet = self.db.query(Wallet).filter(Wallet.user_id == bet.user_id).first()
        if not wallet:
            raise ValueError("Cüzdan yok")
        if result == "won":
            wallet.balance += payout
            transaction = Transaction(
                wallet_id = wallet.wallet_id,
                transaction_type="win",
                amount=payout
            )
            self.db.add(transaction)
        bet.result = result
        bet.payout = payout
            
        self.db.flush()
        self.db.refresh(bet)
        return bet
    def get_bet_by_id(self,bet_id):
        bet = self.db.query(Bet).filter(Bet.bet_id == bet_id).first()
        if not bet:
            raise ValueError("Yok")
        return bet
    def get_user_bets(self,user_id):
        bet = self.db.query(Bet).filter(Bet.user_id == user_id).all()
        if not bet:
            raise ValueError("Bet yok")
        return bet
    