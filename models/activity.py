"""ActivityLog model — audit trail for user actions."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from database.db import Base


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    action = Column(String(100), nullable=False)  # created, updated, deleted, generated, exported, uploaded
    description = Column(Text, nullable=True)
    module = Column(String(100), nullable=True)  # campaign, persona, email, ad, seo, etc.
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "action": self.action,
            "description": self.description,
            "module": self.module,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
