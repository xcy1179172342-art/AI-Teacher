from __future__ import annotations

from storage.data_store import DataStore
from .assignment_catalog import get_default_evaluation_config, list_assignment_specs


class StudentService:
    """Owns student bootstrap data and learning progress logic."""

    def __init__(self, store: DataStore):
        self.store = store

    def ensure_demo_data(self, student_id: str) -> None:
        student = self.store.get_student(student_id)
        if not student:
            self.store.add_student(
                student_id=student_id,
                name="Demo 学生",
                email="demo@example.com",
                level="intermediate",
                language="python",
                metadata={"source": "frontend"},
            )

        if not self.store.get_learning_progress(student_id):
            self.store.update_learning_progress(
                student_id,
                topic="基础语法",
                progress=60,
                metadata={"seed": True},
            )
            self.store.update_learning_progress(
                student_id,
                topic="面向对象",
                progress=70,
                metadata={"seed": True},
            )

        existing_titles = {item.get("title") for item in self.store.list_assignments(student_id)}
        for assignment in list_assignment_specs():
            if assignment["title"] in existing_titles:
                continue

            assignment_id = f"asg_{student_id}_{assignment['key']}"
            self.store.add_assignment(
                assignment_id,
                student_id,
                assignment["title"],
                assignment["description"],
                assignment["due_date"],
            )

        for assignment in list_assignment_specs():
            existing_config = self.store.get_assignment_evaluation_config(assignment["key"])
            if existing_config:
                continue

            default_config = get_default_evaluation_config(assignment["key"])
            if not default_config:
                continue

            self.store.upsert_assignment_evaluation_config(
                assignment_key=assignment["key"],
                title=assignment["title"],
                config=default_config,
                updated_by="seed",
            )

    def build_dashboard(self, student_id: str) -> dict:
        self.ensure_demo_data(student_id)
        stats = self.store.get_student_statistics(student_id)
        return {
            "learning_progress": stats.get("average_progress", 0),
            "code_analyses": stats.get("total_code_analyses", 0),
            "pending_assignments": stats.get("pending_assignments", 0),
        }

    def get_learning_progress_debug(self, student_id: str) -> dict:
        self.ensure_demo_data(student_id)
        rows = self.store.get_learning_progress(student_id)
        progresses = [int(row.get("progress", 0)) for row in rows if row.get("progress") is not None]
        average_progress = round(sum(progresses) / len(progresses), 2) if progresses else 0

        return {
            "student_id": student_id,
            "rows": [
                {
                    "topic": row.get("topic"),
                    "progress": row.get("progress"),
                    "last_updated": row.get("last_updated"),
                    "metadata": row.get("metadata"),
                }
                for row in rows
            ],
            "calculation": {
                "progress_values": progresses,
                "average_progress": average_progress,
                "formula": "AVG(progress) = sum(progress_values) / count(progress_values)",
            },
        }

    def infer_topic_from_code(self, code: str) -> str:
        text = (code or "").lower()
        oop_markers = ["class ", "__init__", "self", "new ", "extends", "implements"]
        if any(marker in text for marker in oop_markers):
            return "面向对象"
        return "基础语法"

    def infer_topic_from_message(self, message: str) -> str:
        text = (message or "").lower()
        oop_markers = ["面向对象", "class", "对象", "继承", "封装", "多态"]
        if any(marker in text for marker in oop_markers):
            return "面向对象"
        return "基础语法"

    def increment_topic_progress(
        self,
        student_id: str,
        topic: str,
        delta: int = 10,
        source: str = "code_analysis",
    ) -> None:
        rows = self.store.get_learning_progress(student_id, topic=topic)
        current = 0
        if rows:
            try:
                current = int(rows[0].get("progress") or 0)
            except (TypeError, ValueError):
                current = 0

        new_value = max(0, min(100, current + int(delta)))
        self.store.update_learning_progress(
            student_id=student_id,
            topic=topic,
            progress=new_value,
            metadata={"source": source, "delta": delta, "from": current, "to": new_value},
        )
