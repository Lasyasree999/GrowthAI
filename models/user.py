"""User model — authentication, roles, profiles."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from database.db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(200), nullable=False, default="")
    role = Column(String(50), nullable=False, default="analyst")  # admin, marketing_manager, content_creator, analyst
    avatar = Column(Text, nullable=True)
    company = Column(String(200), nullable=True)
    phone = Column(String(20), nullable=True)
    bio = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    dark_mode = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "full_name": self.full_name,
            "role": self.role,
            "avatar": self.avatar,
            "company": self.company,
            "phone": self.phone,
            "bio": self.bio,
            "is_active": self.is_active,
            "dark_mode": self.dark_mode,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
