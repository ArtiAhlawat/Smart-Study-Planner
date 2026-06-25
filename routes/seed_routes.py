import json, os
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from database.db import db
from models.subject import Subject
from utils.helpers import success_response, error_response
from routes import subject_bp

SEED_DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "seed_data.json")


def get_seed_data():
    if not os.path.exists(SEED_DATA_PATH):
        return None
    with open(SEED_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@subject_bp.route("/seed", methods=["GET"])
@jwt_required()
def seed_subjects():
    user_id = int(get_jwt_identity())
    seed = get_seed_data()
    if not seed:
        return error_response("Seed data file not found.")

    created = 0
    for name, topics in seed.items():
        existing = Subject.query.filter_by(user_id=user_id, subject_name=name).first()
        if existing:
            if not existing.get_topics():
                existing.set_topics(topics)
                created += 1
        else:
            subject = Subject(
                user_id=user_id,
                subject_name=name,
                difficulty_level="Average",
                study_progress=0,
            )
            subject.set_topics(topics)
            db.session.add(subject)
            created += 1

    db.session.commit()
    return success_response(data={"subjects_created": created}, message=f"Seeded {created} subjects.")


@subject_bp.route("/seed/list", methods=["GET"])
def list_seed_subjects():
    seed = get_seed_data()
    if not seed:
        return error_response("Seed data file not found.")
    return success_response(data={"subjects": list(seed.keys())})
