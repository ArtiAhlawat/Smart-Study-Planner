import json
from datetime import datetime, timezone
from database.db import db


class Subject(db.Model):
    __tablename__ = "subjects"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject_name = db.Column(db.String(120), nullable=False)
    topics = db.Column(db.Text, default="[]")
    difficulty_level = db.Column(
        db.String(20), nullable=False, default="Average"
    )
    study_progress = db.Column(db.Integer, default=0)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    exams = db.relationship("Exam", backref="subject", lazy="dynamic",
                            cascade="all, delete-orphan")
    study_plans = db.relationship("StudyPlan", backref="subject", lazy="dynamic",
                                  cascade="all, delete-orphan")

    DIFFICULTY_WEIGHTS = {"Weak": 3, "Average": 2, "Strong": 1}

    def weight(self):
        return self.DIFFICULTY_WEIGHTS.get(self.difficulty_level, 2)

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
            "subject_name": self.subject_name,
            "topics": self.get_topics(),
            "difficulty_level": self.difficulty_level,
            "study_progress": self.study_progress,
            "created_at": self.created_at.isoformat(),
        }
