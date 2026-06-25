from datetime import datetime, timedelta, date
from database.db import db
from models.subject import Subject
from models.exam import Exam
from models.study_plan import StudyPlan


class TimetableGenerator:
    """Generates a daily study timetable based on subject difficulty,
    exam proximity, and available daily hours."""

    def __init__(self, user_id: int, daily_hours: float = 5):
        self.user_id = user_id
        self.daily_hours = daily_hours

    def generate(self):
        """Main entry point. Returns list of StudyPlan dicts."""
        subjects = Subject.query.filter_by(user_id=self.user_id).all()
        if not subjects:
            return []

        exams = Exam.query.filter_by(user_id=self.user_id).all()
        subject_priority = self._compute_priorities(subjects, exams)
        allocated = self._allocate_hours(subject_priority)
        timetable = self._build_schedule(allocated)
        return self._persist(timetable)

    def _compute_priorities(self, subjects, exams):
        """Assign a composite priority score to each subject.

        Formula:
          base = subject weight (Weak=3, Average=2, Strong=1)
          exam_bonus = (30 - days_remaining) * 0.1  (only if exam exists)
          total = base + exam_bonus
        """
        today = date.today()
        exam_map = {}
        for e in exams:
            days = e.days_remaining()
            exam_map[e.subject_id] = min(days, 30)

        result = []
        for s in subjects:
            base = s.weight()
            days = exam_map.get(s.id, 30)
            exam_bonus = (30 - days) * 0.1
            total = round(base + exam_bonus, 2)
            result.append({"subject": s, "score": total, "days_remaining": days})
        return result

    def _allocate_hours(self, priorities):
        """Distribute daily_hours among subjects proportional to their
        priority score. Subjects with higher score get more time."""
        total_score = sum(p["score"] for p in priorities)
        if total_score == 0:
            for p in priorities:
                p["hours"] = self.daily_hours / len(priorities)
            return priorities

        for p in priorities:
            raw = (p["score"] / total_score) * self.daily_hours
            p["hours"] = round(raw, 2)
        return priorities

    def _build_schedule(self, allocated):
        """Create a list of dicts representing one day's timetable.

        Each entry contains: subject_id, study_date, study_hours,
        task_description, status.
        """
        today = date.today()
        slots = []
        for entry in allocated:
            if entry["hours"] <= 0:
                continue
            subject = entry["subject"]
            slots.append({
                "user_id": self.user_id,
                "subject_id": subject.id,
                "study_date": today,
                "study_hours": entry["hours"],
                "task_description": self._generate_task_desc(subject,
                                                             entry["hours"]),
                "status": "Pending",
            })
        return slots

    def _generate_task_desc(self, subject, hours):
        desc = f"Study {subject.subject_name}"
        level = subject.difficulty_level
        if level == "Weak":
            desc += " - Focus on fundamentals and practice problems."
        elif level == "Average":
            desc += " - Review key concepts and solve exercises."
        else:
            desc += " - Advanced topics and mock tests."
        desc += f" ({hours}h)"
        return desc

    def _persist(self, timetable):
        """Save the generated timetable to the database."""
        objects = []
        for entry in timetable:
            sp = StudyPlan(**entry)
            db.session.add(sp)
            objects.append(sp)
        db.session.commit()
        return [sp.to_dict() for sp in objects]

    def generate_weekly_plan(self):
        """Generate a full weekly plan starting today."""
        weekly = []
        for day_offset in range(7):
            study_date = date.today() + timedelta(days=day_offset)
            subjects = Subject.query.filter_by(user_id=self.user_id).all()
            if not subjects:
                continue
            exams = Exam.query.filter_by(user_id=self.user_id).all()
            priorities = self._compute_priorities(subjects, exams)
            allocated = self._allocate_hours(priorities)

            for entry in allocated:
                if entry["hours"] <= 0:
                    continue
                sp = StudyPlan(
                    user_id=self.user_id,
                    subject_id=entry["subject"].id,
                    study_date=study_date,
                    study_hours=entry["hours"],
                    task_description=self._generate_task_desc(
                        entry["subject"], entry["hours"]
                    ),
                    status="Pending",
                )
                db.session.add(sp)
                weekly.append(sp)
        db.session.commit()
        return [sp.to_dict() for sp in weekly]
