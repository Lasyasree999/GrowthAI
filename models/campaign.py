"""Campaign model — AI-generated marketing campaigns."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Float
from database.db import Base


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(300), nullable=False)
    business_name = Column(String(200), nullable=True)
    product = Column(String(200), nullable=True)
    industry = Column(String(100), nullable=True)
    target_audience = Column(Text, nullable=True)
    goal = Column(String(200), nullable=True)
    budget = Column(Float, nullable=True)
    platform = Column(String(100), nullable=True)
    strategy = Column(Text, nullable=True)  # JSON blob
    status = Column(String(50), default="draft")  # draft, active, paused, completed
    roi_expected = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "business_name": self.business_name,
            "product": self.product,
            "industry": self.industry,
            "target_audience": self.target_audience,
            "goal": self.goal,
            "budget": self.budget,
            "platform": self.platform,
            "strategy": self.strategy,
            "status": self.status,
            "roi_expected": self.roi_expected,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
