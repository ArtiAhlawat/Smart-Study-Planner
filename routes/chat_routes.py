from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from database.db import db
from models.subject import Subject
from models.exam import Exam
from services.ai_service import AIService
from utils.helpers import success_response, error_response
from routes import chat_bp


ai_service = AIService()


@chat_bp.route("/chat", methods=["POST"])
@jwt_required()
def chat():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    message = data.get("message", "").strip()
    if not message:
        return error_response("message is required.")

    subjects = Subject.query.filter_by(user_id=user_id).all()
    exams = Exam.query.filter_by(user_id=user_id).all()

    context = {
        "subjects": [s.subject_name for s in subjects],
        "exams": [
            {"name": e.exam_name, "date": e.exam_date.isoformat()}
            for e in exams
        ],
    }

    response = ai_service.chat(message, user_context=context)

    return success_response(data={
        "response": response,
        "ai_available": ai_service.is_available(),
    })
