from datetime import date, timedelta
from database.db import db
from models.subject import Subject
from models.study_plan import StudyPlan
from models.exam import Exam


class RevisionEngine:
    """Analyses study history and suggests which subjects need revision."""

    def __init__(self, user_id: int):
        self.user_id = user_id

    def get_suggestions(self):
        """Return a list of revision suggestions sorted by priority.

        Each suggestion:
          - subject_id, subject_name, difficulty_level, priority (High/Medium/Low)
          - reason for suggestion
        """
        subjects = Subject.query.filter_by(user_id=self.user_id).all()
        if not subjects:
            return []

        today = date.today()
        suggestions = []

        for subject in subjects:
            days_since_revision = self._days_since_last_study(subject.id, today)
            exam_days = self._nearest_exam_days(subject.id, today)
            difficulty = subject.difficulty_level

            priority, reason = self._calculate_priority(
                difficulty, days_since_revision, exam_days
            )

            suggestions.append({
                "subject_id": subject.id,
                "subject_name": subject.subject_name,
                "difficulty_level": difficulty,
                "priority": priority,
                "reason": reason,
                "days_since_revision": days_since_revision,
                "days_until_exam": exam_days,
            })

        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        suggestions.sort(key=lambda s: priority_order.get(s["priority"], 3))
        return suggestions

    def _days_since_last_study(self, subject_id: int, today: date) -> int:
        """Find the most recent completed study plan for a subject."""
        last = (
            StudyPlan.query
            .filter_by(subject_id=subject_id, user_id=self.user_id,
                       status="Completed")
            .order_by(StudyPlan.study_date.desc())
            .first()
        )
        if not last:
            return 999
        return (today - last.study_date).days

    def _nearest_exam_days(self, subject_id: int, today: date) -> int:
        """Find days until the nearest exam for this subject."""
        nearest = (
            Exam.query
            .filter_by(subject_id=subject_id, user_id=self.user_id)
            .order_by(Exam.exam_date.asc())
            .first()
        )
        if not nearest:
            return 999
        return max(0, (nearest.exam_date - today).days)

    def _calculate_priority(self, difficulty: str, days_since: int,
                            exam_days: int):
        """Determine revision priority based on multiple factors."""
        if difficulty == "Weak":
            if days_since >= 2:
                return "High", "Weak subject not revised in {} days.".format(
                    days_since)
            if exam_days <= 7:
                return "High", "Exam approaching in {} days.".format(exam_days)
            return "Medium", "Weak subject should be revised regularly."

        if difficulty == "Average":
            if days_since >= 5:
                return "High", "Not revised in {} days.".format(days_since)
            if exam_days <= 3:
                return "High", "Exam in {} days.".format(exam_days)
            if days_since >= 3:
                return "Medium", "Due for revision."
            return "Low", "Recently studied."

        if difficulty == "Strong":
            if exam_days <= 5:
                return "Medium", "Exam approaching for strong subject."
            if days_since >= 7:
                return "Medium", "Review to maintain proficiency."
            return "Low", "Subject is in good shape."

        return "Low", "No specific revision needed."

    def get_revision_schedule(self, days: int = 7):
        """Generate a day-by-day revision plan for the next N days."""
        suggestions = self.get_suggestions()
        schedule = []
        high = [s for s in suggestions if s["priority"] == "High"]
        medium = [s for s in suggestions if s["priority"] == "Medium"]
        low = [s for s in suggestions if s["priority"] == "Low"]

        for d in range(days):
            day_date = date.today() + timedelta(days=d)
            day_slots = []
            pool = []
            if d < len(high):
                pool.extend(high[d:d + 1])
            if d < len(medium):
                pool.append(medium[d % len(medium)]) if medium else None
            if len(pool) < 2 and low:
                pool.append(low[d % len(low)])

            for s in pool[:3]:
                day_slots.append({
                    "subject_name": s["subject_name"],
                    "priority": s["priority"],
                })

            schedule.append({
                "date": day_date.isoformat(),
                "day": day_date.strftime("%A"),
                "subjects": day_slots,
            })

        return schedule
