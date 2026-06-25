from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from database.db import db
from models.subject import Subject
from utils.helpers import success_response, error_response
from routes import subject_bp


@subject_bp.route("/subjects", methods=["POST"])
@jwt_required()
def create_subject():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    subject_name = data.get("subject_name", "").strip()
    if not subject_name:
        return error_response("subject_name is required.")

    difficulty = data.get("difficulty_level", "Average")
    if difficulty not in ("Weak", "Average", "Strong"):
        return error_response("difficulty_level must be Weak, Average, or Strong.")

    topics_list = data.get("topics", [])
    if not isinstance(topics_list, list):
        topics_list = [str(topics_list)] if topics_list else []

    subject = Subject(
        user_id=user_id,
        subject_name=subject_name,
        difficulty_level=difficulty,
        study_progress=data.get("study_progress", 0),
    )
    subject.set_topics(topics_list)
    db.session.add(subject)
    db.session.commit()

    return success_response(
        data={"subject": subject.to_dict()},
        message="Subject created.",
        status_code=201,
    )


@subject_bp.route("/subjects", methods=["GET"])
@jwt_required()
def list_subjects():
    user_id = int(get_jwt_identity())
    subjects = Subject.query.filter_by(user_id=user_id).order_by(
        Subject.created_at.desc()
    ).all()
    return success_response(data={"subjects": [s.to_dict() for s in subjects]})


@subject_bp.route("/subjects/<int:subject_id>", methods=["GET"])
@jwt_required()
def get_subject(subject_id):
    user_id = int(get_jwt_identity())
    subject = Subject.query.filter_by(id=subject_id, user_id=user_id).first()
    if not subject:
        return error_response("Subject not found.", status_code=404)
    return success_response(data={"subject": subject.to_dict()})


@subject_bp.route("/subjects/<int:subject_id>", methods=["PUT"])
@jwt_required()
def update_subject(subject_id):
    user_id = int(get_jwt_identity())
    subject = Subject.query.filter_by(id=subject_id, user_id=user_id).first()
    if not subject:
        return error_response("Subject not found.", status_code=404)

    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body is required.")

    if "subject_name" in data:
        subject.subject_name = data["subject_name"].strip()
    if "topics" in data:
        if isinstance(data["topics"], list):
            subject.set_topics(data["topics"])
    if "difficulty_level" in data:
        dl = data["difficulty_level"]
        if dl not in ("Weak", "Average", "Strong"):
            return error_response("difficulty_level must be Weak, Average, or Strong.")
        subject.difficulty_level = dl
    if "study_progress" in data:
        subject.study_progress = max(0, min(100, int(data["study_progress"])))

    db.session.commit()
    return success_response(data={"subject": subject.to_dict()},
                            message="Subject updated.")


@subject_bp.route("/subjects/<int:subject_id>", methods=["DELETE"])
@jwt_required()
def delete_subject(subject_id):
    user_id = int(get_jwt_identity())
    subject = Subject.query.filter_by(id=subject_id, user_id=user_id).first()
    if not subject:
        return error_response("Subject not found.", status_code=404)

    db.session.delete(subject)
    db.session.commit()
    return success_response(message="Subject deleted.")


@subject_bp.route("/subjects/<int:subject_id>/topics", methods=["POST"])
@jwt_required()
def add_topic(subject_id):
    user_id = int(get_jwt_identity())
    subject = Subject.query.filter_by(id=subject_id, user_id=user_id).first()
    if not subject:
        return error_response("Subject not found.", status_code=404)
    data = request.get_json(silent=True)
    if not data or not data.get("topic", "").strip():
        return error_response("Topic text is required.")
    topic = data["topic"].strip()
    topics = subject.get_topics()
    if topic in topics:
        return error_response("Topic already exists.")
    topics.append(topic)
    subject.set_topics(topics)
    db.session.commit()
    return success_response(data={"topics": topics, "index": len(topics) - 1}, message="Topic added.")


@subject_bp.route("/subjects/<int:subject_id>/topics/<int:topic_idx>", methods=["PUT"])
@jwt_required()
def update_topic(subject_id, topic_idx):
    user_id = int(get_jwt_identity())
    subject = Subject.query.filter_by(id=subject_id, user_id=user_id).first()
    if not subject:
        return error_response("Subject not found.", status_code=404)
    data = request.get_json(silent=True)
    if not data or not data.get("topic", "").strip():
        return error_response("Topic text is required.")
    topic = data["topic"].strip()
    topics = subject.get_topics()
    if topic_idx < 0 or topic_idx >= len(topics):
        return error_response("Invalid topic index.")
    if topic in topics and topics[topic_idx] != topic:
        return error_response("Topic already exists.")
    topics[topic_idx] = topic
    subject.set_topics(topics)
    db.session.commit()
    return success_response(data={"topics": topics}, message="Topic updated.")


@subject_bp.route("/subjects/<int:subject_id>/topics/<int:topic_idx>", methods=["DELETE"])
@jwt_required()
def delete_topic(subject_id, topic_idx):
    user_id = int(get_jwt_identity())
    subject = Subject.query.filter_by(id=subject_id, user_id=user_id).first()
    if not subject:
        return error_response("Subject not found.", status_code=404)
    topics = subject.get_topics()
    if topic_idx < 0 or topic_idx >= len(topics):
        return error_response("Invalid topic index.")
    removed = topics.pop(topic_idx)
    subject.set_topics(topics)
    db.session.commit()
    return success_response(data={"topics": topics}, message=f"Topic '{removed}' deleted.")


@subject_bp.route("/subjects/<int:subject_id>/topics/reorder", methods=["PUT"])
@jwt_required()
def reorder_topics(subject_id):
    user_id = int(get_jwt_identity())
    subject = Subject.query.filter_by(id=subject_id, user_id=user_id).first()
    if not subject:
        return error_response("Subject not found.", status_code=404)
    data = request.get_json(silent=True)
    if not data or "from_idx" not in data or "to_idx" not in data:
        return error_response("from_idx and to_idx are required.")
    topics = subject.get_topics()
    from_idx = int(data["from_idx"])
    to_idx = int(data["to_idx"])
    if from_idx < 0 or from_idx >= len(topics) or to_idx < 0 or to_idx >= len(topics):
        return error_response("Invalid indices.")
    item = topics.pop(from_idx)
    topics.insert(to_idx, item)
    subject.set_topics(topics)
    db.session.commit()
    return success_response(data={"topics": topics}, message="Topics reordered.")
