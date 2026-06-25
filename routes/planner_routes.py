from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from database.db import db
from models.study_plan import StudyPlan
from models.progress import Progress
from services.timetable_generator import TimetableGenerator
from services.revision_engine import RevisionEngine
from utils.helpers import success_response, error_response
from routes import planner_bp


@planner_bp.route("/generate-plan", methods=["POST"])
@jwt_required()
def generate_plan():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    daily_hours = float(data.get("daily_hours", 4))
    if daily_hours < 0.25 or daily_hours > 24:
        return error_response("daily_hours must be between 0.25 and 24.")

    generator = TimetableGenerator(user_id=user_id, daily_hours=daily_hours)
    timetable = generator.generate()

    return success_response(
        data={"timetable": timetable, "total_hours": daily_hours},
        message="Timetable generated successfully.",
    )


@planner_bp.route("/generate-weekly-plan", methods=["POST"])
@jwt_required()
def generate_weekly_plan():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    daily_hours = float(data.get("daily_hours", 4))
    if daily_hours < 0.25 or daily_hours > 24:
        return error_response("daily_hours must be between 0.25 and 24.")

    generator = TimetableGenerator(user_id=user_id, daily_hours=daily_hours)
    weekly = generator.generate_weekly_plan()

    return success_response(
        data={"weekly_plan": weekly},
        message="Weekly plan generated.",
    )


@planner_bp.route("/study-plans", methods=["GET"])
@jwt_required()
def list_study_plans():
    user_id = int(get_jwt_identity())
    plans = StudyPlan.query.filter_by(user_id=user_id).order_by(
        StudyPlan.study_date.desc()
    ).all()
    return success_response(
        data={"study_plans": [p.to_dict() for p in plans]}
    )


@planner_bp.route("/study-plans/<int:plan_id>", methods=["PUT"])
@jwt_required()
def update_study_plan(plan_id):
    user_id = int(get_jwt_identity())
    plan = StudyPlan.query.filter_by(id=plan_id, user_id=user_id).first()
    if not plan:
        return error_response("Study plan not found.", status_code=404)

    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    if "status" in data:
        if data["status"] not in ("Pending", "Completed"):
            return error_response("status must be Pending or Completed.")
        plan.status = data["status"]
    if "study_hours" in data:
        plan.study_hours = max(0, float(data["study_hours"]))
    if "task_description" in data:
        plan.task_description = data["task_description"]

    db.session.commit()
    return success_response(data={"study_plan": plan.to_dict()},
                            message="Study plan updated.")


@planner_bp.route("/study-plans/<int:plan_id>", methods=["DELETE"])
@jwt_required()
def delete_study_plan(plan_id):
    user_id = int(get_jwt_identity())
    plan = StudyPlan.query.filter_by(id=plan_id, user_id=user_id).first()
    if not plan:
        return error_response("Study plan not found.", status_code=404)

    db.session.delete(plan)
    db.session.commit()
    return success_response(message="Study plan deleted.")


# --- Progress ---

@planner_bp.route("/progress", methods=["POST"])
@jwt_required()
def create_progress():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    study_plan_id = data.get("study_plan_id")
    if study_plan_id:
        plan = StudyPlan.query.filter_by(id=study_plan_id,
                                         user_id=user_id).first()
        if not plan:
            return error_response("Study plan not found.", status_code=404)
        plan.status = "Completed"

    from datetime import date
    progress = Progress(
        user_id=user_id,
        study_plan_id=study_plan_id,
        completion_percentage=float(data.get("completion_percentage", 100)),
        hours_completed=float(data.get("hours_completed", 0)),
        date=data.get("date", date.today().isoformat()),
    )
    db.session.add(progress)
    db.session.commit()

    return success_response(
        data={"progress": progress.to_dict()},
        message="Progress recorded.",
        status_code=201,
    )


@planner_bp.route("/progress", methods=["GET"])
@jwt_required()
def list_progress():
    user_id = int(get_jwt_identity())
    from datetime import date, timedelta

    records = Progress.query.filter_by(user_id=user_id).order_by(
        Progress.date.desc()
    ).all()

    total_hours = sum(r.hours_completed for r in records)
    total_plans = StudyPlan.query.filter_by(user_id=user_id).count()
    completed_plans = StudyPlan.query.filter_by(
        user_id=user_id, status="Completed"
    ).count()
    completion_rate = round(
        (completed_plans / total_plans * 100) if total_plans > 0 else 0, 1
    )

    streak = 0
    check_date = date.today()
    while True:
        day_records = Progress.query.filter(
            Progress.user_id == user_id,
            Progress.date == check_date,
        ).first()
        if day_records:
            streak += 1
            check_date -= timedelta(days=1)
        else:
            break

    return success_response(data={
        "progress_records": [r.to_dict() for r in records],
        "total_hours_completed": round(total_hours, 1),
        "total_plans": total_plans,
        "completed_plans": completed_plans,
        "completion_rate": completion_rate,
        "current_streak": streak,
    })


# --- Revision Suggestions ---

@planner_bp.route("/revision-suggestions", methods=["GET"])
@jwt_required()
def revision_suggestions():
    user_id = int(get_jwt_identity())
    engine = RevisionEngine(user_id=user_id)
    suggestions = engine.get_suggestions()
    return success_response(data={"revision_suggestions": suggestions})


@planner_bp.route("/revision-schedule", methods=["GET"])
@jwt_required()
def revision_schedule():
    user_id = int(get_jwt_identity())
    days = request.args.get("days", 7, type=int)
    engine = RevisionEngine(user_id=user_id)
    schedule = engine.get_revision_schedule(days=days)
    return success_response(data={"revision_schedule": schedule})
