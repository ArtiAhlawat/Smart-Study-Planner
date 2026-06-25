from datetime import datetime
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from database.db import db
from models.exam import Exam
from models.subject import Subject
from utils.helpers import success_response, error_response
from routes import exam_bp


@exam_bp.route("/exams", methods=["POST"])
@jwt_required()
def create_exam():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    subject_id = data.get("subject_id")
    exam_name = data.get("exam_name", "").strip()
    exam_date_str = data.get("exam_date")

    if not subject_id or not exam_name or not exam_date_str:
        return error_response("subject_id, exam_name, and exam_date are required.")

    subject = Subject.query.filter_by(id=subject_id, user_id=user_id).first()
    if not subject:
        return error_response("Subject not found.", status_code=404)

    try:
        exam_date = datetime.strptime(exam_date_str, "%Y-%m-%d").date()
    except ValueError:
        return error_response("exam_date must be in YYYY-MM-DD format.")

    priority = data.get("priority", "Medium")
    if priority not in ("High", "Medium", "Low"):
        return error_response("priority must be High, Medium, or Low.")

    topics_list = data.get("topics", [])
    if not isinstance(topics_list, list):
        topics_list = [str(topics_list)] if topics_list else []

    exam = Exam(
        user_id=user_id,
        subject_id=subject_id,
        exam_name=exam_name,
        exam_date=exam_date,
        priority=priority,
    )
    exam.set_topics(topics_list)
    db.session.add(exam)
    db.session.commit()

    return success_response(
        data={"exam": exam.to_dict()},
        message="Exam created.",
        status_code=201,
    )


@exam_bp.route("/exams", methods=["GET"])
@jwt_required()
def list_exams():
    user_id = int(get_jwt_identity())
    exams = Exam.query.filter_by(user_id=user_id).order_by(
        Exam.exam_date.asc()
    ).all()
    return success_response(data={"exams": [e.to_dict() for e in exams]})


@exam_bp.route("/exams/<int:exam_id>", methods=["PUT"])
@jwt_required()
def update_exam(exam_id):
    user_id = int(get_jwt_identity())
    exam = Exam.query.filter_by(id=exam_id, user_id=user_id).first()
    if not exam:
        return error_response("Exam not found.", status_code=404)

    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    if "exam_name" in data:
        exam.exam_name = data["exam_name"].strip()
    if "topics" in data:
        if isinstance(data["topics"], list):
            exam.set_topics(data["topics"])
    if "exam_date" in data:
        try:
            exam.exam_date = datetime.strptime(data["exam_date"], "%Y-%m-%d").date()
        except ValueError:
            return error_response("exam_date must be in YYYY-MM-DD format.")
    if "priority" in data:
        if data["priority"] not in ("High", "Medium", "Low"):
            return error_response("priority must be High, Medium, or Low.")
        exam.priority = data["priority"]
    if "subject_id" in data:
        subject = Subject.query.filter_by(id=data["subject_id"],
                                          user_id=user_id).first()
        if not subject:
            return error_response("Subject not found.", status_code=404)
        exam.subject_id = data["subject_id"]

    db.session.commit()
    return success_response(data={"exam": exam.to_dict()},
                            message="Exam updated.")


@exam_bp.route("/exams/<int:exam_id>", methods=["DELETE"])
@jwt_required()
def delete_exam(exam_id):
    user_id = int(get_jwt_identity())
    exam = Exam.query.filter_by(id=exam_id, user_id=user_id).first()
    if not exam:
        return error_response("Exam not found.", status_code=404)

    db.session.delete(exam)
    db.session.commit()
    return success_response(message="Exam deleted.")
