from datetime import datetime, timezone
from database.db import db


class StudyPlan(db.Model):
    __tablename__ = "study_plans"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    study_date = db.Column(db.Date, nullable=False)
    study_hours = db.Column(db.Float, nullable=False, default=1.0)
    task_description = db.Column(db.Text, default="")
    status = db.Column(db.String(20), default="Pending")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "subject_id": self.subject_id,
            "study_date": self.study_date.isoformat(),
            "study_hours": self.study_hours,
            "task_description": self.task_description,
            "status": self.status,
        }
