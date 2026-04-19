from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

from core.socratic_agent import SocraticAgent
from routes import register_routes
from services import AssignmentService, AuthService, ChatService, EvaluationService, FollowupSuggestionService, StudentService
from storage.data_store import DataStore


def create_app() -> Flask:
    load_dotenv()

    base_dir = Path(__file__).resolve().parent
    db_path = base_dir / "ai_teacher.db"
    static_dir = base_dir / "frontend" / "public"

    store = DataStore(db_path=str(db_path))
    agent = SocraticAgent()
    student_service = StudentService(store)
    auth_service = AuthService(store)
    chat_service = ChatService(agent, store, student_service)
    evaluation_service = EvaluationService(store)
    followup_service = FollowupSuggestionService()
    assignment_service = AssignmentService(store, student_service, evaluation_service)

    app = Flask(__name__)
    app.config["SECRET_KEY"] = "ai-teacher-dev-secret-key"
    CORS(app)

    register_routes(
        app,
        auth_service=auth_service,
        chat_service=chat_service,
        student_service=student_service,
        assignment_service=assignment_service,
        followup_service=followup_service,
        static_dir=static_dir,
    )
    return app
