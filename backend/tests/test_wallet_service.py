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


@pytest.fixture
def wallet_context():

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

        yield db, user_service, wallet_service

    engine.dispose()


def test_create_wallet(wallet_context):

    db, user_service, wallet_service = wallet_context

    # 1. Önce kullanıcı oluştur
    user = user_service.create_user(
        username="secki",
        email="secki@test.com",
        hashed_password="test_hash_value"
    )

    # 2. Kullanıcı için cüzdan oluştur
    wallet = wallet_service.create_wallet(
        user_id=user.user_id
    )

    # 3. Değişiklikleri kaydet
    db.commit()

    # 4. Cüzdan bilgilerini kontrol et
    assert wallet is not None

    assert wallet.wallet_id is not None

    assert wallet.user_id == user.user_id

    assert wallet.balance == 0

    # 5. Veritabanından cüzdanı tekrar sorgula
    saved_wallet = db.query(Wallet).filter(
        Wallet.user_id == user.user_id
    ).first()

    assert saved_wallet is not None

    assert saved_wallet.wallet_id == wallet.wallet_id

def test_deposit(wallet_context):
    db, user_service, wallet_service = wallet_context

    user = user_service.create_user(
        username="deposit_user",
        email="deposit@test.com",
        hashed_password="test_hash"
    )

    wallet = wallet_service.create_wallet(user.user_id)

    updated_wallet, transaction = wallet_service.deposit(
        wallet_id=wallet.wallet_id,
        amount=500
    )

    db.commit()

    assert updated_wallet.balance == 500
    assert transaction.amount == 500
    assert transaction.transaction_type == "deposit"
    assert transaction.wallet_id == wallet.wallet_id

    assert wallet_service.get_balance(wallet.wallet_id) == 500

def test_withdraw(wallet_context):
    db, user_service, wallet_service = wallet_context

    user = user_service.create_user(
        username="withdraw_user",
        email="withdraw@test.com",
        hashed_password="test_hash"
    )

    wallet = wallet_service.create_wallet(user.user_id)

    wallet_service.deposit(
        wallet_id=wallet.wallet_id,
        amount=500
    )

    updated_wallet, transaction = wallet_service.withdraw(
        wallet_id=wallet.wallet_id,
        amount=200
    )

    db.commit()

    assert updated_wallet.balance == 300
    assert transaction.amount == 200
    assert transaction.transaction_type == "withdraw"
    assert transaction.wallet_id == wallet.wallet_id

    assert wallet_service.get_balance(wallet.wallet_id) == 300

def test_withdraw_insufficient_balance(wallet_context):
    db, user_service, wallet_service = wallet_context

    user = user_service.create_user(
        username="insufficient_user",
        email="insufficient@test.com",
        hashed_password="test_hash"
    )

    wallet = wallet_service.create_wallet(user.user_id)

    wallet_service.deposit(
        wallet_id=wallet.wallet_id,
        amount=100
    )

    with pytest.raises(ValueError, match="Yetersiz bakiye"):
        wallet_service.withdraw(
            wallet_id=wallet.wallet_id,
            amount=500
        )

    assert wallet_service.get_balance(wallet.wallet_id) == 100

@pytest.mark.parametrize("amount", [0, -50, -100])
def test_deposit_invalid_amount(wallet_context, amount):
    db, user_service, wallet_service = wallet_context

    user = user_service.create_user(
        username="invalid_deposit_user",
        email="invalid_deposit@test.com",
        hashed_password="test_hash"
    )

    wallet = wallet_service.create_wallet(user.user_id)

    with pytest.raises(ValueError, match="Geçersiz yatırım"):
        wallet_service.deposit(
            wallet_id=wallet.wallet_id,
            amount=amount
        )

    assert wallet_service.get_balance(wallet.wallet_id) == 0


@pytest.mark.parametrize("amount", [0, -50, -100])
def test_withdraw_invalid_amount(wallet_context, amount):
    db, user_service, wallet_service = wallet_context

    user = user_service.create_user(
        username="invalid_withdraw_user",
        email="invalid_withdraw@test.com",
        hashed_password="test_hash"
    )

    wallet = wallet_service.create_wallet(user.user_id)

    wallet_service.deposit(
        wallet_id=wallet.wallet_id,
        amount=500
    )

    with pytest.raises(ValueError, match="Geçersiz seçim"):
        wallet_service.withdraw(
            wallet_id=wallet.wallet_id,
            amount=amount
        )

    assert wallet_service.get_balance(wallet.wallet_id) == 500

def test_transaction_records(wallet_context):
    db, user_service, wallet_service = wallet_context

    user = user_service.create_user(
        username="transaction_user",
        email="transaction@test.com",
        hashed_password="test_hash"
    )

    wallet = wallet_service.create_wallet(user.user_id)

    wallet_service.deposit(
        wallet_id=wallet.wallet_id,
        amount=500
    )

    wallet_service.withdraw(
        wallet_id=wallet.wallet_id,
        amount=200
    )

    db.commit()

    transactions = db.query(Transaction).filter(
        Transaction.wallet_id == wallet.wallet_id
    ).all()

    assert len(transactions) == 2

    deposit_transaction = next(
        t for t in transactions
        if t.transaction_type == "deposit"
    )

    withdraw_transaction = next(
        t for t in transactions
        if t.transaction_type == "withdraw"
    )

    assert deposit_transaction.amount == 500
    assert withdraw_transaction.amount == 200

    assert wallet_service.get_balance(wallet.wallet_id) == 300