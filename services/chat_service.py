from __future__ import annotations

import uuid
from datetime import datetime

from core.socratic_agent import SocraticAgent
from storage.data_store import DataStore

from .student_service import StudentService


class ChatService:
    """Coordinates agent responses and learning updates."""

    def __init__(self, agent: SocraticAgent, store: DataStore, student_service: StudentService):
        self.agent = agent
        self.store = store
        self.student_service = student_service

    def handle_chat(
        self,
        *,
        message: str,
        is_code: bool,
        student_id: str,
        session_id: str,
    ) -> dict:
        self.student_service.ensure_demo_data(student_id)
        response = self.agent.process_message(message or "", is_code=is_code)

        if is_code:
            self._record_code_analysis(
                student_id=student_id,
                session_id=session_id,
                code=message or "",
                response=response,
            )
            topic = self.student_service.infer_topic_from_code(message or "")
            self.student_service.increment_topic_progress(
                student_id=student_id,
                topic=topic,
                delta=10,
                source="code_analysis",
            )
        else:
            topic = self.student_service.infer_topic_from_message(message or "")
            self.student_service.increment_topic_progress(
                student_id=student_id,
                topic=topic,
                delta=2,
                source="chat",
            )

        return {"response": response, "success": True}

    def _record_code_analysis(
        self,
        *,
        student_id: str,
        session_id: str,
        code: str,
        response: str,
    ) -> None:
        analysis_id = f"ana_{uuid.uuid4().hex}"
        self.store.add_code_analysis(
            analysis_id=analysis_id,
            student_id=student_id,
            session_id=session_id,
            code=code,
            analysis_result={"response": response, "created_at": datetime.now().isoformat()},
            language="unknown",
        )
