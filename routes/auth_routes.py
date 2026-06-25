from datetime import date, timedelta
from flask import request
from flask_jwt_extended import (
    create_access_token, create_refresh_token, jwt_required,
    get_jwt_identity
)
from database.db import db
from models.user import User
from models.achievement import Achievement
from models.progress import Progress
from models.study_plan import StudyPlan
from models.subject import Subject
from utils.helpers import (
    validate_email, validate_password, hash_password,
    verify_password, success_response, error_response
)
from routes import auth_bp


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not all([name, email, password]):
        return error_response("Name, email, and password are required.")

    if not validate_email(email):
        return error_response("Invalid email format.")

    valid_pwd, pwd_errors = validate_password(password)
    if not valid_pwd:
        return error_response("Password validation failed.", errors=pwd_errors)

    if User.query.filter_by(email=email).first():
        return error_response("Email already registered.", status_code=409)

    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        course=data.get("course", ""),
        year=data.get("year", ""),
    )
    db.session.add(user)
    db.session.commit()

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return success_response(
        data={
            "user": user.to_dict(),
            "access_token": access_token,
            "refresh_token": refresh_token,
        },
        message="Registration successful.",
        status_code=201,
    )


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return error_response("Email and password are required.")

    user = User.query.filter_by(email=email).first()
    if not user or not verify_password(password, user.password_hash):
        return error_response("Invalid email or password.", status_code=401)

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return success_response(
        data={
            "user": user.to_dict(),
            "access_token": access_token,
            "refresh_token": refresh_token,
        },
        message="Login successful.",
    )


@auth_bp.route("/profile", methods=["GET"])
@jwt_required()
def get_profile():
    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)
    if not user:
        return error_response("User not found.", status_code=404)
    return success_response(data={"user": user.to_dict()})


@auth_bp.route("/profile", methods=["PUT"])
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)
    if not user:
        return error_response("User not found.", status_code=404)

    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    if "name" in data:
        user.name = data["name"].strip()
    if "course" in data:
        user.course = data["course"].strip()
    if "year" in data:
        user.year = data["year"].strip()
    if "study_goal" in data:
        user.study_goal = data["study_goal"].strip()
    if "email" in data:
        new_email = data["email"].strip().lower()
        if not validate_email(new_email):
            return error_response("Invalid email format.")
        existing = User.query.filter_by(email=new_email).first()
        if existing and existing.id != user_id:
            return error_response("Email already in use.", status_code=409)
        user.email = new_email

    db.session.commit()
    return success_response(data={"user": user.to_dict()}, message="Profile updated successfully.")


@auth_bp.route("/achievements", methods=["GET"])
@jwt_required()
def get_achievements():
    user_id = int(get_jwt_identity())
    today = date.today()

    progress_records = Progress.query.filter_by(user_id=user_id).all()
    total_hours = round(sum(p.hours_completed for p in progress_records), 1)

    total_plans = StudyPlan.query.filter_by(user_id=user_id).count()
    completed_plans = StudyPlan.query.filter_by(user_id=user_id, status="Completed").count()
    completion_rate = round((completed_plans / total_plans * 100) if total_plans > 0 else 0, 1)

    today_done = StudyPlan.query.filter(
        StudyPlan.user_id == user_id,
        StudyPlan.status == "Completed",
        StudyPlan.study_date == today,
    ).count()

    streak = 0
    check_date = today
    streak_dates = set()
    for p in Progress.query.with_entities(Progress.date).filter(
        Progress.user_id == user_id
    ).distinct().all():
        streak_dates.add(p.date)
    while check_date in streak_dates:
        streak += 1
        check_date -= timedelta(days=1)

    subjects = Subject.query.filter_by(user_id=user_id).all()
    all_topics_completed = all(
        s.study_progress >= 100 if s.study_progress is not None else False
        for s in subjects
    ) if subjects else False

    month_start = today.replace(day=1)
    month_plans = StudyPlan.query.filter(
        StudyPlan.user_id == user_id,
        StudyPlan.study_date >= month_start,
        StudyPlan.study_date <= today,
    ).all()
    month_total = len(month_plans)
    month_done = sum(1 for p in month_plans if p.status == "Completed")
    perfect_month = month_total > 0 and month_done == month_total

    badges_config = {
        "quick_start":       {"name": "Quick Start",      "icon": "fa-rocket",        "unlocked": today_done >= 1},
        "7_day_streak":      {"name": "7-Day Streak",     "icon": "fa-fire",          "unlocked": streak >= 7},
        "15_tasks":          {"name": "15 Tasks",         "icon": "fa-calendar-check","unlocked": completed_plans >= 15},
        "top_scorer":        {"name": "Top Scorer",       "icon": "fa-star",          "unlocked": completion_rate >= 90 and total_plans >= 5},
        "50_hours":          {"name": "50 Hours",         "icon": "fa-clock",         "unlocked": total_hours >= 50},
        "smart_learner":     {"name": "Smart Learner",    "icon": "fa-brain",         "unlocked": all_topics_completed},
        "30_day_streak":     {"name": "30-Day Streak",    "icon": "fa-crown",         "unlocked": streak >= 30},
        "perfect_month":     {"name": "Perfect Month",    "icon": "fa-award",         "unlocked": perfect_month},
    }

    existing = {a.badge for a in Achievement.query.filter_by(user_id=user_id).all()}
    newly_unlocked = []

    for key, cfg in badges_config.items():
        if cfg["unlocked"] and key not in existing:
            ach = Achievement(user_id=user_id, badge=key)
            db.session.add(ach)
            newly_unlocked.append(cfg["name"])

    if newly_unlocked:
        db.session.commit()

    unlocked_badges = set()
    unlocked_dates = {}
    for a in Achievement.query.filter_by(user_id=user_id).all():
        unlocked_badges.add(a.badge)
        unlocked_dates[a.badge] = a.unlocked_at.isoformat()

    badges = []
    for key, cfg in badges_config.items():
        badges.append({
            "id": key,
            "name": cfg["name"],
            "icon": cfg["icon"],
            "unlocked": key in unlocked_badges,
            "unlocked_at": unlocked_dates.get(key),
            "progress": _badge_progress(key, streak, total_hours, completed_plans,
                                        completion_rate, total_plans, all_topics_completed,
                                        perfect_month, today_done),
        })

    return success_response(data={
        "badges": badges,
        "stats": {
            "streak": streak,
            "total_hours": total_hours,
            "tasks_completed": completed_plans,
            "achievements_count": len(unlocked_badges),
        },
    })


def _badge_progress(key, streak, hours, tasks_done, rate, total_plans,
                    all_topics, perfect_month, today_done):
    progress = {
        "quick_start":   100 if today_done >= 1 else 0,
        "7_day_streak":  min(100, int(streak / 7 * 100)),
        "15_tasks":      min(100, int(tasks_done / 15 * 100)),
        "top_scorer":    min(100, int(rate)) if total_plans >= 5 else int(min(100, total_plans / 5 * 100)),
        "50_hours":      min(100, int(hours / 50 * 100)),
        "smart_learner": 100 if all_topics else 0,
        "30_day_streak": min(100, int(streak / 30 * 100)),
        "perfect_month": 100 if perfect_month else 0,
    }
    return progress.get(key, 0)
