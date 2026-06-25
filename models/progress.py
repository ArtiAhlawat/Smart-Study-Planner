from datetime import datetime, timezone, date
from database.db import db


class Progress(db.Model):
    __tablename__ = "progress"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    study_plan_id = db.Column(db.Integer, db.ForeignKey("study_plans.id"),
                              nullable=True)
    completion_percentage = db.Column(db.Float, default=0.0)
    hours_completed = db.Column(db.Float, default=0.0)
    date = db.Column(db.Date, nullable=False, default=date.today)

    study_plan = db.relationship("StudyPlan", backref="progress_entries")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "study_plan_id": self.study_plan_id,
            "completion_percentage": self.completion_percentage,
            "hours_completed": self.hours_completed,
            "date": self.date.isoformat(),
        }
