from datetime import datetime, timezone
from database.db import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    course = db.Column(db.String(120), default="")
    year = db.Column(db.String(50), default="")
    study_goal = db.Column(db.String(200), default="")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    subjects = db.relationship("Subject", backref="user", lazy="dynamic",
                               cascade="all, delete-orphan")
    exams = db.relationship("Exam", backref="user", lazy="dynamic",
                            cascade="all, delete-orphan")
    study_plans = db.relationship("StudyPlan", backref="user", lazy="dynamic",
                                  cascade="all, delete-orphan")
    progress_entries = db.relationship("Progress", backref="user", lazy="dynamic",
                                       cascade="all, delete-orphan")
    achievements = db.relationship("Achievement", backref="user", lazy="dynamic",
                                   cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "course": self.course,
            "year": self.year,
            "study_goal": self.study_goal,
            "created_at": self.created_at.isoformat(),
        }
