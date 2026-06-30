"""Lead model — lead scoring and management."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Float
from database.db import Base


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(255), nullable=True)
    company = Column(String(200), nullable=True)
    source = Column(String(100), nullable=True)  # organic, referral, paid, social, email
    phone = Column(String(20), nullable=True)
    score = Column(Float, default=0.0)
    status = Column(String(20), default="cold")  # cold, warm, hot
    probability = Column(Float, nullable=True)
    priority = Column(String(20), default="medium")  # low, medium, high, critical
    conversion_score = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    meta_data = Column(Text, nullable=True)  # JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "company": self.company,
            "source": self.source,
            "score": self.score,
            "status": self.status,
            "probability": self.probability,
            "priority": self.priority,
            "conversion_score": self.conversion_score,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
