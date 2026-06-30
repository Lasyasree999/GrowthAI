"""
GrowthPilot AI — Database Models Package
==========================================
Import all models here so Base.metadata picks them up.
"""

from models.user import User
from models.campaign import Campaign
from models.persona import Persona
from models.content import GeneratedContent
from models.report import Report
from models.analytics import AnalyticsMetric
from models.document import Document, DocumentChunk
from models.chat import ChatHistory
from models.lead import Lead
from models.activity import ActivityLog
from models.notification import Notification

__all__ = [
    "User",
    "Campaign",
    "Persona",
    "GeneratedContent",
    "Report",
    "AnalyticsMetric",
    "Document",
    "DocumentChunk",
    "ChatHistory",
    "Lead",
    "ActivityLog",
    "Notification",
]
