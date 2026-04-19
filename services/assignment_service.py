from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict

from storage.data_store import DataStore

from .assignment_catalog import (
    get_assignment_spec,
    get_assignment_spec_by_key,
    get_default_evaluation_config,
    list_assignment_specs,
)
from .evaluation_service import EvaluationService
from .student_service import StudentService


class AssignmentService:
    """Handles assignments, submissions, history, and teacher evaluation configs."""

    def __init__(
        self,
        store: DataStore,
        student_service: StudentService,
        evaluation_service: EvaluationService,
    ):
        self.store = store
        self.student_service = student_service
        self.evaluation_service = evaluation_service

    def list_assignments(self, *, student_id: str) -> dict:
        self.student_service.ensure_demo_data(student_id)
        assignments = self.store.list_assignments(student_id)

        items = []
        for assignment in assignments:
            spec = get_assignment_spec(assignment.get("title")) or {}
            latest_evaluation = None
            if assignment.get("assignment_id"):
                evaluations = self.store.get_submission_evaluations(
                    assignment_id=assignment["assignment_id"],
                    student_id=student_id,
                )
                if evaluations:
                    latest_evaluation = self._repair_evaluation_payload(
                        evaluations[0],
                        assignment_key=spec.get("key", ""),
                    )

            items.append(
                {
                    "assignment_id": assignment["assignment_id"],
                    "assignment_key": spec.get("key"),
                    "title": assignment["title"],
                    "description": assignment["description"],
                    "due_date": assignment["due_date"],
                    "status": assignment["status"],
                    "submitted_at": assignment["submitted_at"],
                    "grade": assignment["grade"],
                    "feedback": latest_evaluation["feedback"] if latest_evaluation else assignment["feedback"],
                    "language": spec.get("language"),
                }
            )

        return {"success": True, "student_id": student_id, "assignments": items}

    def get_assignment_detail(
        self,
        *,
        student_id: str,
        assignment_id: str = "",
        title: str = "",
    ) -> dict:
        assignment = self._resolve_assignment(
            student_id=student_id,
            assignment_id=assignment_id,
            title=title,
        )
        if "error" in assignment:
            return assignment["error"]

        target = assignment["assignment"]
        spec = get_assignment_spec(target["title"]) or {}
        latest_feedback = target.get("feedback")
        evaluations = self.store.get_submission_evaluations(
            assignment_id=target["assignment_id"],
            student_id=student_id,
        )
        if evaluations:
            latest_feedback = self._repair_evaluation_payload(
                evaluations[0],
                assignment_key=spec.get("key", ""),
            )["feedback"]
        return {
            "success": True,
            "assignment": {
                "assignment_id": target["assignment_id"],
                "assignment_key": spec.get("key"),
                "title": target["title"],
                "description": target["description"],
                "due_date": target["due_date"],
                "status": target["status"],
                "submitted_at": target["submitted_at"],
                "grade": target["grade"],
                "feedback": latest_feedback,
                "language": spec.get("language"),
                "detail_sections": spec.get("detail_sections", []),
                "evaluation_config_summary": self._build_evaluation_config_summary(spec.get("key")),
            },
            "status_code": 200,
        }

    def get_assignment_history(
        self,
        *,
        student_id: str,
        assignment_id: str = "",
        title: str = "",
    ) -> dict:
        assignment = self._resolve_assignment(
            student_id=student_id,
            assignment_id=assignment_id,
            title=title,
        )
        if "error" in assignment:
            return assignment["error"]

        target = assignment["assignment"]
        spec = get_assignment_spec(target["title"]) or {}
        submissions = self.store.get_assignment_submissions(
            assignment_id=target["assignment_id"],
            student_id=student_id,
        )
        evaluations = self.store.get_submission_evaluations(
            assignment_id=target["assignment_id"],
            student_id=student_id,
        )
        evaluation_by_submission = {
            evaluation["submission_id"]: evaluation for evaluation in evaluations
        }

        history = []
        for submission in submissions:
            evaluation = evaluation_by_submission.get(submission["submission_id"])
            repaired_evaluation = (
                self._repair_evaluation_payload(evaluation, assignment_key=spec.get("key", ""))
                if evaluation
                else None
            )
            history.append(
                {
                    "submission_id": submission["submission_id"],
                    "submitted_at": submission["submitted_at"],
                    "status": submission["status"],
                    "content_length": len(submission.get("submission_content") or ""),
                    "submission_content": submission.get("submission_content") or "",
                    "evaluation": repaired_evaluation,
                }
            )

        return {
            "success": True,
            "assignment_id": target["assignment_id"],
            "title": target["title"],
            "history": history,
            "status_code": 200,
        }

    def submit_assignment(
        self,
        *,
        student_id: str,
        assignment_id: str = "",
        title: str = "",
        submission_content: str = "",
    ) -> dict:
        assignment = self._resolve_assignment(
            student_id=student_id,
            assignment_id=assignment_id,
            title=title,
        )
        if "error" in assignment:
            return assignment["error"]

        target = assignment["assignment"]
        spec = get_assignment_spec(target["title"]) or {}
        submitted_at = datetime.now().isoformat()
        submission_id = f"sub_{uuid.uuid4().hex}"
        self.store.add_assignment_submission(
            submission_id=submission_id,
            assignment_id=target["assignment_id"],
            student_id=student_id,
            title=target["title"],
            submission_content=submission_content,
            metadata={"submitted_via": "student_portal"},
        )

        evaluation = self.evaluation_service.evaluate_submission(
            title=target["title"],
            assignment_key=spec.get("key", ""),
            submission_content=submission_content,
        )
        evaluation_id = f"eval_{uuid.uuid4().hex}"
        self.store.add_submission_evaluation(
            evaluation_id=evaluation_id,
            submission_id=submission_id,
            assignment_id=target["assignment_id"],
            student_id=student_id,
            score=evaluation["score"],
            max_score=evaluation["max_score"],
            passed=evaluation["passed"],
            summary=evaluation["summary"],
            feedback=evaluation["feedback"],
            rubric=evaluation["rubric"],
            evaluation_result=evaluation["evaluation_result"],
        )

        self.store.update_assignment(
            target["assignment_id"],
            {
                "status": "completed",
                "submitted_at": submitted_at,
                "grade": f"{int(evaluation['score'])}/{int(evaluation['max_score'])}",
                "feedback": evaluation["feedback"],
            },
        )

        return {
            "success": True,
            "message": "作业提交成功，已生成评测结果",
            "submission": {
                "submission_id": submission_id,
                "assignment_id": target["assignment_id"],
                "assignment_key": spec.get("key"),
                "title": target["title"],
                "submitted_at": submitted_at,
                "status": "submitted",
            },
            "evaluation": {
                "evaluation_id": evaluation_id,
                "score": evaluation["score"],
                "max_score": evaluation["max_score"],
                "passed": evaluation["passed"],
                "summary": evaluation["summary"],
                "feedback": evaluation["feedback"],
                "rubric": evaluation["rubric"],
                "evaluation_result": evaluation["evaluation_result"],
            },
            "dashboard": self.student_service.build_dashboard(student_id),
            "status_code": 200,
        }

    def list_evaluation_configs(self) -> dict:
        known_configs = {
            item["assignment_key"]: item for item in self.store.list_assignment_evaluation_configs()
        }
        configs = []
        for spec in list_assignment_specs():
            item = known_configs.get(spec["key"])
            config = item.get("config") if item else get_default_evaluation_config(spec["key"]) or {}
            configs.append(
                {
                    "assignment_key": spec["key"],
                    "title": spec["title"],
                    "updated_by": item.get("updated_by") if item else "default_seed",
                    "updated_at": item.get("updated_at") if item else None,
                    "pass_threshold": config.get("pass_threshold", 60),
                    "llm_review_enabled": config.get("llm_review_enabled", False),
                    "dimension_count": len(config.get("dimensions", [])),
                }
            )
        return {"success": True, "configs": configs}

    def get_evaluation_config(self, *, assignment_key: str = "", title: str = "") -> dict:
        resolved = self._resolve_assignment_spec(assignment_key=assignment_key, title=title)
        if "error" in resolved:
            return resolved["error"]

        spec = resolved["spec"]
        config_entry = self.store.get_assignment_evaluation_config(spec["key"])
        config = config_entry["config"] if config_entry else get_default_evaluation_config(spec["key"])
        config = self._repair_evaluation_config(spec["key"], config or {})
        if config_entry and config != config_entry.get("config"):
            self.store.upsert_assignment_evaluation_config(
                assignment_key=spec["key"],
                title=spec["title"],
                config=config,
                updated_by=config_entry.get("updated_by") or "auto_repair",
            )
        return {
            "success": True,
            "assignment_key": spec["key"],
            "title": spec["title"],
            "config": config,
            "status_code": 200,
        }

    def update_evaluation_config(
        self,
        *,
        assignment_key: str = "",
        title: str = "",
        payload: Dict[str, Any] | None = None,
        updated_by: str = "teacher",
    ) -> dict:
        resolved = self._resolve_assignment_spec(assignment_key=assignment_key, title=title)
        if "error" in resolved:
            return resolved["error"]

        spec = resolved["spec"]
        merged = self._merge_evaluation_config(
            base_config=get_default_evaluation_config(spec["key"]) or {},
            override=payload or {},
            assignment_key=spec["key"],
            title=spec["title"],
        )
        valid, message = self._validate_evaluation_config(merged)
        if not valid:
            return {"success": False, "message": message, "status_code": 400}

        self.store.upsert_assignment_evaluation_config(
            assignment_key=spec["key"],
            title=spec["title"],
            config=merged,
            updated_by=updated_by,
        )
        return {
            "success": True,
            "assignment_key": spec["key"],
            "title": spec["title"],
            "config": merged,
            "message": "教师评测配置已更新",
            "status_code": 200,
        }

    def _resolve_assignment(
        self,
        *,
        student_id: str,
        assignment_id: str = "",
        title: str = "",
    ) -> dict:
        self.student_service.ensure_demo_data(student_id)

        if assignment_id:
            target = self.store.get_assignment(assignment_id)
            if not target or target.get("student_id") != student_id:
                return {"error": {"success": False, "message": "未找到对应作业", "status_code": 404}}
            return {"assignment": target}

        clean_title = (title or "").strip()
        if not clean_title:
            return {"error": {"success": False, "message": "缺少作业标识", "status_code": 400}}

        assignments = self.store.list_assignments(student_id)
        target = next((item for item in assignments if item.get("title") == clean_title), None)
        if not target:
            return {"error": {"success": False, "message": "未找到对应作业", "status_code": 404}}
        return {"assignment": target}

    def _resolve_assignment_spec(self, *, assignment_key: str = "", title: str = "") -> dict:
        spec = None
        if assignment_key:
            spec = get_assignment_spec_by_key(assignment_key)
        elif title:
            spec = get_assignment_spec(title)

        if not spec:
            return {"error": {"success": False, "message": "未找到对应作业配置", "status_code": 404}}
        return {"spec": spec}

    def _build_evaluation_config_summary(self, assignment_key: str | None) -> dict | None:
        if not assignment_key:
            return None
        config_entry = self.store.get_assignment_evaluation_config(assignment_key)
        config = config_entry["config"] if config_entry else get_default_evaluation_config(assignment_key)
        config = self._repair_evaluation_config(assignment_key, config or {})
        if not config:
            return None
        return {
            "pass_threshold": config.get("pass_threshold", 60),
            "llm_review_enabled": config.get("llm_review_enabled", False),
            "dimension_count": len(config.get("dimensions", [])),
        }

    def _looks_broken_text(self, value: str | None) -> bool:
        text = (value or "").strip()
        if not text:
            return False
        if "??" in text:
            return True
        if text and set(text) == {"?"}:
            return True
        return False

    def _repair_evaluation_config(self, assignment_key: str, config: Dict[str, Any]) -> Dict[str, Any]:
        base = get_default_evaluation_config(assignment_key) or {}
        if not config:
            return base

        repaired = dict(config)
        if self._looks_broken_text(repaired.get("grading_standard")):
            repaired["grading_standard"] = base.get("grading_standard", repaired.get("grading_standard"))
        if self._looks_broken_text(repaired.get("reference_answer")):
            repaired["reference_answer"] = base.get("reference_answer", repaired.get("reference_answer"))

        grading_basis = list(repaired.get("grading_basis") or [])
        base_grading_basis = list(base.get("grading_basis") or [])
        repaired_grading_basis = []
        for index, item in enumerate(grading_basis):
            fallback = base_grading_basis[index] if index < len(base_grading_basis) else ""
            repaired_grading_basis.append(
                fallback if self._looks_broken_text(item) and fallback else item
            )
        if repaired_grading_basis:
            repaired["grading_basis"] = repaired_grading_basis

        repaired_dimensions = []
        current_dimensions = list(config.get("dimensions") or [])
        base_dimensions = list(base.get("dimensions") or [])

        for index, dimension in enumerate(current_dimensions):
            item = dict(dimension)
            fallback = base_dimensions[index] if index < len(base_dimensions) else {}
            if self._looks_broken_text(item.get("name")):
                item["name"] = fallback.get("name") or item.get("key") or f"维度 {index + 1}"
            criteria = list(item.get("criteria") or [])
            fallback_criteria = list(fallback.get("criteria") or [])
            repaired_criteria = []
            for criteria_index, criteria_item in enumerate(criteria):
                fallback_criteria_item = (
                    fallback_criteria[criteria_index]
                    if criteria_index < len(fallback_criteria)
                    else ""
                )
                repaired_criteria.append(
                    fallback_criteria_item
                    if self._looks_broken_text(criteria_item) and fallback_criteria_item
                    else criteria_item
                )
            if repaired_criteria:
                item["criteria"] = repaired_criteria

            mapped_checks = list(item.get("mapped_checks") or [])
            fallback_mapped_checks = list(fallback.get("mapped_checks") or [])
            repaired_mapped_checks = []
            for mapped_index, mapped_item in enumerate(mapped_checks):
                fallback_mapped_item = (
                    fallback_mapped_checks[mapped_index]
                    if mapped_index < len(fallback_mapped_checks)
                    else ""
                )
                repaired_mapped_checks.append(
                    fallback_mapped_item
                    if self._looks_broken_text(mapped_item) and fallback_mapped_item
                    else mapped_item
                )
            if repaired_mapped_checks:
                item["mapped_checks"] = repaired_mapped_checks
            repaired_dimensions.append(item)

        repaired["dimensions"] = repaired_dimensions
        if self._looks_broken_text(repaired.get("title")):
            repaired["title"] = base.get("title", repaired.get("title"))
        return repaired

    def _repair_evaluation_payload(self, evaluation: Dict[str, Any], *, assignment_key: str) -> Dict[str, Any]:
        if not evaluation:
            return evaluation

        config_entry = self.store.get_assignment_evaluation_config(assignment_key) if assignment_key else None
        config = self._repair_evaluation_config(
            assignment_key,
            (config_entry or {}).get("config") or get_default_evaluation_config(assignment_key) or {},
        )
        dimension_names = [item.get("name") or f"维度 {index + 1}" for index, item in enumerate(config.get("dimensions", []))]

        rubric = []
        weak_dimensions = []
        for index, item in enumerate(evaluation.get("rubric") or []):
            repaired_item = dict(item)
            if self._looks_broken_text(repaired_item.get("name")) and index < len(dimension_names):
                repaired_item["name"] = dimension_names[index]
            if repaired_item.get("passed") is False:
                weak_dimensions.append(repaired_item.get("name") or f"维度 {index + 1}")
            rubric.append(repaired_item)

        feedback = evaluation.get("feedback") or ""
        if self._looks_broken_text(feedback):
            if evaluation.get("passed"):
                feedback = "本次提交已经满足当前教师设定的主要评判维度。"
                if weak_dimensions:
                    feedback += f" 下一步建议继续优化这些维度：{'、'.join(weak_dimensions)}。"
            else:
                feedback = f"建议优先修复以下薄弱维度：{'、'.join(weak_dimensions or ['核心要求'])}。"

        return {
            "evaluation_id": evaluation.get("evaluation_id"),
            "score": evaluation.get("score"),
            "max_score": evaluation.get("max_score"),
            "passed": evaluation.get("passed"),
            "summary": evaluation.get("summary"),
            "feedback": feedback,
            "rubric": rubric,
            "evaluation_result": evaluation.get("evaluation_result"),
        }

    def _merge_evaluation_config(
        self,
        *,
        base_config: Dict[str, Any],
        override: Dict[str, Any],
        assignment_key: str,
        title: str,
    ) -> Dict[str, Any]:
        merged = dict(base_config)
        merged.update({key: value for key, value in override.items() if value is not None})
        merged["assignment_key"] = assignment_key
        merged["title"] = title
        return merged

    def _validate_evaluation_config(self, config: Dict[str, Any]) -> tuple[bool, str]:
        dimensions = config.get("dimensions") or []
        if not dimensions:
            return False, "至少需要一个评分维度"

        total_score = 0.0
        for dimension in dimensions:
            name = (dimension.get("name") or "").strip()
            max_score = dimension.get("max_score")
            if not name:
                return False, "评分维度名称不能为空"
            if not isinstance(max_score, (int, float)) or max_score <= 0:
                return False, f"评分维度 {name} 的分值必须大于 0"
            total_score += float(max_score)

        if total_score <= 0:
            return False, "评分维度总分必须大于 0"
        return True, ""
