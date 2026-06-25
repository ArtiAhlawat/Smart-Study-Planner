from datetime import datetime, date, timedelta
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from database.db import db
from models.subject import Subject
from models.exam import Exam
from models.study_plan import StudyPlan
from models.progress import Progress
from utils.helpers import success_response, error_response
from routes import analytics_bp

import pandas as pd


@analytics_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard():
    user_id = int(get_jwt_identity())
    today = date.today()

    total_subjects = Subject.query.filter_by(user_id=user_id).count()
    upcoming_exams = Exam.query.filter(
        Exam.user_id == user_id,
        Exam.exam_date >= today,
    ).count()

    total_plans = StudyPlan.query.filter_by(user_id=user_id).count()
    completed_plans = StudyPlan.query.filter_by(user_id=user_id, status="Completed").count()
    completion_rate = round((completed_plans / total_plans * 100) if total_plans > 0 else 0, 1)

    progress_records = Progress.query.filter_by(user_id=user_id).all()
    total_hours = round(sum(p.hours_completed for p in progress_records), 1)

    today_progress = Progress.query.filter(
        Progress.user_id == user_id,
        Progress.date == today,
    ).all()
    hours_today = round(sum(p.hours_completed for p in today_progress), 1)

    today_plans = StudyPlan.query.filter(
        StudyPlan.user_id == user_id,
        StudyPlan.study_date == today,
    ).all()
    today_total = len(today_plans)
    today_done = sum(1 for p in today_plans if p.status == "Completed")
    productivity = round((today_done / today_total * 100) if today_total > 0 else 0, 1)

    streak = 0
    check_date = today
    streak_dates = set(
        p.date for p in Progress.query.with_entities(Progress.date)
        .filter(Progress.user_id == user_id)
        .distinct().all()
    )
    while check_date in streak_dates:
        streak += 1
        check_date -= timedelta(days=1)

    return success_response(data={
        "total_subjects": total_subjects,
        "upcoming_exams": upcoming_exams,
        "total_tasks": total_plans,
        "completed_tasks": completed_plans,
        "completion_rate": completion_rate,
        "study_streak": streak,
        "total_study_hours": total_hours,
        "hours_today": hours_today,
        "productivity": productivity,
        "tasks_done": today_done,
    })


@analytics_bp.route("/analytics", methods=["GET"])
@jwt_required()
def analytics():
    user_id = int(get_jwt_identity())

    subjects = Subject.query.filter_by(user_id=user_id).all()
    subject_wise_progress = [
        {
            "subject_name": s.subject_name,
            "difficulty_level": s.difficulty_level,
            "study_progress": s.study_progress if s.study_progress else 0,
        }
        for s in subjects
    ]

    weekly_data = _get_weekly_hours(user_id)
    monthly_data = _get_monthly_hours(user_id)

    weak_subs = [s for s in subjects if s.difficulty_level == "Weak"]
    weak_start = sum(s.study_progress for s in weak_subs) if weak_subs else 0
    weak_target = len(weak_subs) * 80 if weak_subs else 1
    weak_improvement = round((weak_start / weak_target) * 100) if weak_subs else 0

    records = Progress.query.filter_by(user_id=user_id).all()
    total_hours = round(sum(r.hours_completed for r in records), 1)

    total_plans = StudyPlan.query.filter_by(user_id=user_id).count()
    completed_plans = StudyPlan.query.filter_by(user_id=user_id, status="Completed").count()
    completion_rate = round((completed_plans / total_plans * 100) if total_plans > 0 else 0, 1)

    exams = Exam.query.filter_by(user_id=user_id).all()
    readiness_scores = []
    for e in exams:
        days_left = e.days_remaining()
        subject = db.session.get(Subject, e.subject_id)
        progress = subject.study_progress if subject else 0
        score = _exam_readiness(progress, days_left)
        readiness_scores.append({
            "exam_name": e.exam_name,
            "subject_name": subject.subject_name if subject else "",
            "days_remaining": days_left,
            "readiness_score": score,
        })

    avg_readiness = round(
        sum(r["readiness_score"] for r in readiness_scores) /
        len(readiness_scores) if readiness_scores else 0, 1
    )

    return success_response(data={
        "total_study_hours": total_hours,
        "completion_rate": completion_rate,
        "weak_subject_improvement": weak_improvement,
        "average_readiness": avg_readiness,
        "subject_wise_progress": subject_wise_progress,
        "weekly_study_hours": weekly_data,
        "monthly_study_hours": monthly_data,
        "exam_readiness": readiness_scores,
    })


def _get_weekly_hours(user_id: int) -> list:
    today = date.today()
    start = today - timedelta(days=6)
    records = Progress.query.filter(
        Progress.user_id == user_id,
        Progress.date >= start,
        Progress.date <= today,
    ).all()

    if not records:
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        return [{"day": d, "hours": 0.0} for d in days]

    df = pd.DataFrame(
        [(r.date.isoformat(), r.hours_completed) for r in records],
        columns=["date", "hours"],
    )
    all_dates = pd.date_range(start=start, end=today, freq="D")
    df["date"] = pd.to_datetime(df["date"])
    df = (
        df.groupby("date")["hours"]
        .sum()
        .reindex(all_dates, fill_value=0)
        .reset_index()
    )
    df.columns = ["date", "hours"]
    df["day"] = df["date"].dt.strftime("%a")
    return df[["day", "hours"]].to_dict(orient="records")


def _get_monthly_hours(user_id: int) -> list:
    today = date.today()
    start = today - timedelta(days=29)
    records = Progress.query.filter(
        Progress.user_id == user_id,
        Progress.date >= start,
        Progress.date <= today,
    ).all()

    if not records:
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        return [{"month": m, "hours": 0.0} for m in months]

    df = pd.DataFrame(
        [(r.date.isoformat(), r.hours_completed) for r in records],
        columns=["date", "hours"],
    )
    df["date"] = pd.to_datetime(df["date"])
    df["week"] = df["date"].dt.isocalendar().week.astype(int)
    weekly = df.groupby("week")["hours"].sum().reset_index()
    return weekly.to_dict(orient="records")


def _exam_readiness(progress: int, days_left: int) -> int:
    """Calculate exam readiness score (0-100).
    Combines study progress with time remaining."""
    if days_left <= 0:
        return progress
    time_factor = max(0, min(100, 100 - (days_left * 2)))
    readiness = int(round(progress * 0.6 + time_factor * 0.4))
    return min(100, max(0, readiness))
