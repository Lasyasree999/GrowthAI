"""GeneratedContent model — all AI-generated marketing content."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from database.db import Base


class GeneratedContent(Base):
    __tablename__ = "generated_content"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    content_type = Column(String(50), nullable=False, index=True)  # email, social, ad, seo, landing_page, blog, calendar
    title = Column(String(500), nullable=True)
    platform = Column(String(100), nullable=True)
    input_data = Column(Text, nullable=True)  # JSON — original input parameters
    content = Column(Text, nullable=False)  # JSON — generated output
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "content_type": self.content_type,
            "title": self.title,
            "platform": self.platform,
            "input_data": self.input_data,
            "content": self.content,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
