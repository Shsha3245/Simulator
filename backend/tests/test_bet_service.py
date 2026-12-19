import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.base import Base

from models.user import User
from models.wallet import Wallet
from models.transaction import Transaction
from models.bet import Bet

from service.user_service import UserService
from service.wallet_service import WalletService
from service.bet_service import BetService


@pytest.fixture
def bet_context():

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    SessionForTest = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    with SessionForTest() as db:

        user_service = UserService(db)
        wallet_service = WalletService(db)
        bet_service = BetService(db, wallet_service)

        user = user_service.create_user(
            username="secki",
            email="secki@test.com",
            hashed_password="test_hash"
        )

        wallet = wallet_service.create_wallet(
            user_id=user.user_id
        )

        wallet_service.deposit(
            wallet_id=wallet.wallet_id,
            amount=1000
        )

        db.commit()

        yield db, user, wallet, bet_service

    engine.dispose()


# 1. Bahis oluşturma

def test_create_bet(bet_context):

    db, user, wallet, bet_service = bet_context

    bet = bet_service.create_bet(
        user_id=user.user_id,
        game_type="coinflip",
        wallet_id=wallet.wallet_id,
        bet_amount=200,
        bet_choice="heads"
    )

    db.commit()

    assert bet is not None
    assert bet.bet_id is not None
    assert bet.user_id == user.user_id
    assert bet.bet_amount == 200
    assert bet.game_type == "coinflip"
    assert bet.bet_choice == "heads"
    assert bet.result == "pending"
    assert bet.payout == 0


# 2. Bakiyeden bahis tutarının düşülmesi

def test_bet_balance_deduction(bet_context):

    db, user, wallet, bet_service = bet_context

    bet_service.create_bet(
        user_id=user.user_id,
        game_type="coinflip",
        wallet_id=wallet.wallet_id,
        bet_amount=300,
        bet_choice="tails"
    )

    db.commit()
    db.refresh(wallet)

    assert wallet.balance == 700


# 3. Yetersiz bakiye kontrolü

def test_bet_insufficient_balance(bet_context):

    db, user, wallet, bet_service = bet_context

    with pytest.raises(ValueError, match="Yetersiz bakiye"):

        bet_service.create_bet(
            user_id=user.user_id,
            game_type="coinflip",
            wallet_id=wallet.wallet_id,
            bet_amount=1500,
            bet_choice="heads"
        )

    assert wallet.balance == 1000


# 4. Geçersiz bahis miktarı

@pytest.mark.parametrize("amount", [0, -50, -100])
def test_invalid_bet_amount(bet_context, amount):

    db, user, wallet, bet_service = bet_context

    with pytest.raises(ValueError, match="Geçersiz seçim"):

        bet_service.create_bet(
            user_id=user.user_id,
            game_type="coinflip",
            wallet_id=wallet.wallet_id,
            bet_amount=amount,
            bet_choice="heads"
        )

    assert wallet.balance == 1000


# 5. Kazanılan bahis

def test_settle_bet_win(bet_context):

    db, user, wallet, bet_service = bet_context

    bet = bet_service.create_bet(
        user_id=user.user_id,
        game_type="coinflip",
        wallet_id=wallet.wallet_id,
        bet_amount=200,
        bet_choice="heads"
    )

    settled_bet = bet_service.settle_bet(
        bet_id=bet.bet_id,
        result="won",
        payout=400
    )

    db.commit()
    db.refresh(wallet)

    assert settled_bet.result == "won"
    assert settled_bet.payout == 400
    assert wallet.balance == 1200


# 6. Kaybedilen bahis

def test_settle_bet_loss(bet_context):

    db, user, wallet, bet_service = bet_context

    bet = bet_service.create_bet(
        user_id=user.user_id,
        game_type="coinflip",
        wallet_id=wallet.wallet_id,
        bet_amount=200,
        bet_choice="tails"
    )

    settled_bet = bet_service.settle_bet(
        bet_id=bet.bet_id,
        result="lost",
        payout=0
    )

    db.commit()
    db.refresh(wallet)

    assert settled_bet.result == "lost"
    assert settled_bet.payout == 0
    assert wallet.balance == 800


# 7. Aynı bahsin ikinci kez sonuçlandırılması

def test_double_settlement(bet_context):

    db, user, wallet, bet_service = bet_context

    bet = bet_service.create_bet(
        user_id=user.user_id,
        game_type="coinflip",
        wallet_id=wallet.wallet_id,
        bet_amount=100,
        bet_choice="heads"
    )

    bet_service.settle_bet(
        bet_id=bet.bet_id,
        result="won",
        payout=200
    )

    db.commit()

    with pytest.raises(ValueError, match="Sonuçlandırılmış"):

        bet_service.settle_bet(
            bet_id=bet.bet_id,
            result="won",
            payout=200
        )

    db.refresh(wallet)

    assert wallet.balance == 1100


# 8. Geçersiz sonuç ve ödeme kontrolü

@pytest.mark.parametrize(
    "result,payout",
    [
        ("invalid", 0),
        ("lost", 100),
        ("won", 0),
        ("won", -100)
    ]
)
def test_invalid_settlement(bet_context, result, payout):

    db, user, wallet, bet_service = bet_context

    bet = bet_service.create_bet(
        user_id=user.user_id,
        game_type="coinflip",
        wallet_id=wallet.wallet_id,
        bet_amount=100,
        bet_choice="heads"
    )

    with pytest.raises(ValueError):

        bet_service.settle_bet(
            bet_id=bet.bet_id,
            result=result,
            payout=payout
        )

    assert bet.result == "pending"
    assert wallet.balance == 900


# 9. Bet ID ile sorgulama

def test_get_bet_by_id(bet_context):

    db, user, wallet, bet_service = bet_context

    created_bet = bet_service.create_bet(
        user_id=user.user_id,
        game_type="coinflip",
        wallet_id=wallet.wallet_id,
        bet_amount=150,
        bet_choice="heads"
    )

    found_bet = bet_service.get_bet_by_id(
        bet_id=created_bet.bet_id
    )

    assert found_bet.bet_id == created_bet.bet_id
    assert found_bet.bet_amount == 150


# 10. Kullanıcının bahis geçmişi

def test_get_user_bets(bet_context):

    db, user, wallet, bet_service = bet_context

    for amount in [100, 200, 300]:

        bet_service.create_bet(
            user_id=user.user_id,
            game_type="coinflip",
            wallet_id=wallet.wallet_id,
            bet_amount=amount,
            bet_choice="heads"
        )

    bets = bet_service.get_user_bets(
        user_id=user.user_id
    )

    assert len(bets) == 3
    assert sum(b.bet_amount for b in bets) == 600


# 11. Transaction kayıtları

def test_bet_transaction_records(bet_context):

    db, user, wallet, bet_service = bet_context

    bet = bet_service.create_bet(
        user_id=user.user_id,
        game_type="coinflip",
        wallet_id=wallet.wallet_id,
        bet_amount=200,
        bet_choice="heads"
    )

    bet_service.settle_bet(
        bet_id=bet.bet_id,
        result="won",
        payout=400
    )

    db.commit()

    transactions = db.query(Transaction).filter(
        Transaction.wallet_id == wallet.wallet_id
    ).all()

    # Başlangıçtaki deposit dahil 3 işlem olmalı.
    assert len(transactions) == 3

    types = [t.transaction_type for t in transactions]

    assert types.count("deposit") == 1
    assert types.count("bet") == 1
    assert types.count("win") == 1

    bet_transaction = next(
        t for t in transactions
        if t.transaction_type == "bet"
    )

    win_transaction = next(
        t for t in transactions
        if t.transaction_type == "win"
    )

    assert bet_transaction.amount == 200
    assert win_transaction.amount == 400


# 12. Başka kullanıcıya ait cüzdanla bahis engellenmeli

def test_bet_with_another_users_wallet(bet_context):

    db, user, wallet, bet_service = bet_context

    other_user = User(
        username="ahmet",
        email="ahmet@test.com",
        hashed_password="test_hash"
    )

    db.add(other_user)
    db.flush()

    with pytest.raises(ValueError, match="Cüzdan yok"):

        bet_service.create_bet(
            user_id=other_user.user_id,
            game_type="coinflip",
            wallet_id=wallet.wallet_id,
            bet_amount=100,
            bet_choice="heads"
        )

    assert wallet.balance == 1000