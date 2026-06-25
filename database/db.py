from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    db.init_app(app)
    with app.app_context():
        from models.user import User
        from models.subject import Subject
        from models.exam import Exam
        from models.study_plan import StudyPlan
        from models.progress import Progress
        from models.achievement import Achievement

        db.create_all()
