import json
from datetime import datetime, timezone
from database.db import db


class Exam(db.Model):
    __tablename__ = "exams"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    exam_name = db.Column(db.String(120), nullable=False)
    topics = db.Column(db.Text, default="[]")
    exam_date = db.Column(db.Date, nullable=False)
    priority = db.Column(db.String(20), default="Medium")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    PRIORITY_WEIGHTS = {"High": 3, "Medium": 2, "Low": 1}

    def days_remaining(self):
        from datetime import date
        delta = self.exam_date - date.today()
        return max(0, delta.days)

    def priority_weight(self):
        return self.PRIORITY_WEIGHTS.get(self.priority, 2)

    def get_topics(self):
        try:
            return json.loads(self.topics) if self.topics else []
        except (json.JSONDecodeError, TypeError):
            return []

    def set_topics(self, topics_list):
        self.topics = json.dumps(topics_list if topics_list else [])

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "subject_id": self.subject_id,
            "exam_name": self.exam_name,
            "topics": self.get_topics(),
            "exam_date": self.exam_date.isoformat(),
            "priority": self.priority,
            "days_remaining": self.days_remaining(),
        }
