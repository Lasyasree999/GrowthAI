"""Persona model — AI-generated customer personas."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from database.db import Base


class Persona(Base):
    __tablename__ = "personas"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    age = Column(String(20), nullable=True)
    gender = Column(String(50), nullable=True)
    location = Column(String(200), nullable=True)
    profession = Column(String(200), nullable=True)
    income = Column(String(100), nullable=True)
    interests = Column(Text, nullable=True)
    goals = Column(Text, nullable=True)
    persona_data = Column(Text, nullable=True)  # Full JSON persona output
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "location": self.location,
            "profession": self.profession,
            "income": self.income,
            "interests": self.interests,
            "goals": self.goals,
            "persona_data": self.persona_data,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
