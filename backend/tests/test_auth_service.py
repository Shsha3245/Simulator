import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from database.base import Base
from models.user import User
from models.wallet import Wallet
from models.transaction import Transaction  # Metadata'ya kayit icin
from models.bet import Bet  # Metadata'ya kayit icin
from service.user_service import UserService
from service.wallet_service import WalletService
from service.auth_service import AuthService


@pytest.fixture
def auth_context():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionForTest = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with SessionForTest() as db:
        user_service = UserService(db)
        wallet_service = WalletService(db)
        auth_service = AuthService(db, user_service, wallet_service)
        yield db, auth_service

    engine.dispose()


def test_register_creates_user_and_zero_balance_wallet(auth_context):
    db, auth_service = auth_context

    user = auth_service.register(
        username="test_secki",
        email="test_secki@example.com",
        password="GucluTestSifresi123!",
    )

    saved_user = db.query(User).filter(User.user_id == user.user_id).first()
    wallet = db.query(Wallet).filter(Wallet.user_id == user.user_id).first()

    assert saved_user is not None
    assert saved_user.username == "test_secki"
    assert saved_user.hashed_password != "GucluTestSifresi123!"
    assert wallet is not None
    assert wallet.balance == 0


def test_login_success(auth_context):
    db, auth_service = auth_context

    created_user = auth_service.register(
        username="secki",
        email="secki@test.com",
        password="Test123456!"
    )

    logged_user = auth_service.login(
        username="secki",
        password="Test123456!"
    )

    assert logged_user is not None
    assert logged_user.user_id == created_user.user_id
    assert logged_user.username == "secki"

def test_login_wrong_password(auth_context):
    db, auth_service = auth_context

    auth_service.register(
        username="secki",
        email="secki@test.com",
        password="Test123456!"
    )

    with pytest.raises(ValueError, match="Kullanıcı adı veya şifre hatalı"):
        auth_service.login(
            username="secki",
            password="YanlisSifre123!"
        )

def test_register_duplicate_username(auth_context):
    db, auth_service = auth_context

    auth_service.register(
        username="secki",
        email="secki@test.com",
        password="Test123456!"
    )

    with pytest.raises(ValueError, match="Bu kullanıcı adı kullanılıyor"):
        auth_service.register(
            username="secki",
            email="farkli@test.com",
            password="Test987654!"
        )

def test_register_duplicate_email(auth_context):
    db, auth_service = auth_context

    auth_service.register(
        username="secki",
        email="secki@test.com",
        password="Test123456!"
    )

    with pytest.raises(ValueError, match="Bu mail kayıtlı"):
        auth_service.register(
            username="ahmet",
            email="secki@test.com",
            password="Test987654!"
        )
def test_register_rollback(auth_context, monkeypatch):
    db, auth_service = auth_context

    def fake_create_wallet(user_id):
        raise ValueError("Cüzdan oluşturulamadı")

    monkeypatch.setattr(
        auth_service.wallet_service,
        "create_wallet",
        fake_create_wallet
    )

    with pytest.raises(ValueError, match="Cüzdan oluşturulamadı"):
        auth_service.register(
            username="rollback_test",
            email="rollback@test.com",
            password="Test123456!"
        )

    user = db.query(User).filter(
        User.username == "rollback_test"
    ).first()

    assert user is None