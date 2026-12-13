from models.user import User

class UserService:
    def __init__(self,db):
        self.db = db

    
    def create_user(self,username,email,hashed_password):
        checked_username = self.db.query(User).filter(User.username == username).first()
        if checked_username:
            raise ValueError("Bu kullanıcı adı kullanılıyor")
        checked_email = self.db.query(User).filter(User.email == email).first()
        if checked_email:
            raise ValueError("Bu mail kayıtlı")
        new_user = User(username=username,email=email,hashed_password=hashed_password)
        self.db.add(new_user)
        self.db.commit()
        self.db.refresh(new_user)
        return new_user

    def get_userID(self,user_id):
        user = self.db.query(User).filter(User.user_id == user_id).first()
        if not user:
            raise ValueError("Kullanıcı bulnmadı")
        return user
    def get_user_mail(self,email):
        user = self.db.query(User).filter(User.email == email).first()
        return user
    def get_username(self,username):
        user = self.db.query(User).filter(User.username == username).first()
        return user        
        
