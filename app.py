from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
from database.db import init_db
from routes import auth_bp, subject_bp, exam_bp, planner_bp, analytics_bp, chat_bp
from utils.helpers import error_response


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    init_db(app)

    jwt = JWTManager(app)

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return error_response("Invalid or expired token.", status_code=401)

    @jwt.unauthorized_loader
    def unauthorized_callback(reason):
        return error_response("Authorization token is missing.", status_code=401)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(subject_bp)
    app.register_blueprint(exam_bp)
    app.register_blueprint(planner_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(chat_bp)

    @app.route("/api/health")
    def health():
        from utils.helpers import success_response
        return success_response(data={"status": "healthy"},
                                message="Smart Study Planner AI is running.")

    @app.errorhandler(404)
    def not_found(e):
        return error_response("Endpoint not found.", status_code=404)

    @app.errorhandler(405)
    def method_not_allowed(e):
        return error_response("Method not allowed.", status_code=405)

    @app.errorhandler(500)
    def server_error(e):
        return error_response("Internal server error.", status_code=500)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)
