"""Analytics model — marketing KPIs and metrics."""

from datetime import datetime, date
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Float, Date
from database.db import Base


class AnalyticsMetric(Base):
    __tablename__ = "analytics_metrics"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    metric_type = Column(String(100), nullable=False, index=True)  # revenue, conversions, ctr, engagement, bounce_rate, roi, traffic
    metric_value = Column(Float, nullable=False)
    label = Column(String(200), nullable=True)  # e.g. campaign name, source name
    meta_data = Column(Text, nullable=True)  # JSON extra info
    date = Column(Date, default=date.today)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "metric_type": self.metric_type,
            "metric_value": self.metric_value,
            "label": self.label,
            "metadata": self.meta_data,
            "date": self.date.isoformat() if self.date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
