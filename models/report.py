"""Report model — generated marketing reports."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from database.db import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    report_type = Column(String(100), nullable=False)  # marketing, executive, performance, campaign
    content = Column(Text, nullable=True)  # JSON report data
    summary = Column(Text, nullable=True)
    file_path = Column(String(500), nullable=True)  # Path to exported PDF/Excel
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "report_type": self.report_type,
            "content": self.content,
            "summary": self.summary,
            "file_path": self.file_path,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
