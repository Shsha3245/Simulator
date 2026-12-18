import bcrypt
from service.user_service import UserService

class AuthService:
    def __init__(self,db,user_service,wallet_service):
        self.db = db
        self.user_service = user_service
        self.wallet_service = wallet_service
    def hash_password(self,password):
        password_bytes = password.encode("utf-8")
        hashed_password = bcrypt.hashpw(
            password_bytes,
            bcrypt.gensalt()
        )
        return hashed_password.decode("utf-8")
    def verify_password(self,password,hashed_password):
        password_bytes = password.encode("utf-8")
        hashed_password_bytes = hashed_password.encode("utf-8")
        sonuc = bcrypt.checkpw(
            password_bytes,
            hashed_password_bytes
        )
        return sonuc
    def register(self,username,email,password):
        try:
            hashed = self.hash_password(password=password)
            user = self.user_service.create_user(
                username=username,
                email=email,
                hashed_password=hashed
            )
            wallet = self.wallet_service.create_wallet(
                user_id = user.user_id
            )
            self.db.commit()
            return user
        except Exception:
            self.db.rollback()
            raise
    def login(self, username, password):
        user = self.user_service.get_username(username)
        if not user:
            raise ValueError("Kullanıcı adı veya şifre hatalı")
        verify = self.verify_password(
            password,
            user.hashed_password
        )
        if not verify:
            raise ValueError("Kullanıcı adı veya şifre hatalı")
        return user
