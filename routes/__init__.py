from flask import Blueprint

auth_bp = Blueprint("auth", __name__, url_prefix="/api")
subject_bp = Blueprint("subjects", __name__, url_prefix="/api")
exam_bp = Blueprint("exams", __name__, url_prefix="/api")
planner_bp = Blueprint("planner", __name__, url_prefix="/api")
analytics_bp = Blueprint("analytics", __name__, url_prefix="/api")
chat_bp = Blueprint("chat", __name__, url_prefix="/api")

from routes.auth_routes import *
from routes.subject_routes import *
from routes.seed_routes import *
from routes.exam_routes import *
from routes.planner_routes import *
from routes.analytics_routes import *
from routes.chat_routes import *
