# backend/models/ticket.py
import json
from datetime import datetime
from models import db

class Ticket(db.Model):
    __tablename__ = 'tickets'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(50), default='Open')
    priority = db.Column(db.String(50), default='Medium Priority')
    reported_date = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_date = db.Column(db.DateTime, nullable=True)
    image_url = db.Column(db.Text, nullable=True)
    assigned_to = db.Column(db.String(100), nullable=True)
    feedback_text = db.Column(db.Text, nullable=True)
    feedback_rating = db.Column(db.Integer, nullable=True)
    comments_json = db.Column(db.Text, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    def to_dict(self):
        try:
            comments = json.loads(self.comments_json) if self.comments_json else []
        except Exception:
            comments = []

        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "location": self.location,
            "status": self.status,
            "priority": self.priority,
            "reported_date": self.reported_date.isoformat() if self.reported_date else None,
            "resolved_date": self.resolved_date.isoformat() if self.resolved_date else None,
            "assigned_to": self.assigned_to,
            "image_url": self.image_url,
            "feedback_text": self.feedback_text,
            "feedback_rating": self.feedback_rating,
            "comments": comments,
            "user_id": self.user_id
        }