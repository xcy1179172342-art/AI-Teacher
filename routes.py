from __future__ import annotations

from pathlib import Path

from flask import jsonify, request, send_from_directory, session


def register_routes(
    app,
    *,
    auth_service,
    chat_service,
    student_service,
    assignment_service,
    followup_service,
    static_dir: Path,
) -> None:
    def session_payload() -> dict:
        username = session.get("username")
        role = session.get("role")
        if not username or not role:
            return {"authenticated": False}
        account = auth_service.store.get_auth_account(username)
        if not account:
            session.clear()
            return {"authenticated": False}
        return auth_service.build_session_payload(account)

    def student_guard():
        payload = session_payload()
        if not payload.get("authenticated") or payload.get("role") != "student":
            return None, (jsonify({"success": False, "message": "请先登录学生账号。"}), 401)
        return payload, None

    def teacher_guard():
        payload = session_payload()
        if not payload.get("authenticated") or payload.get("role") != "teacher":
            return None, (jsonify({"success": False, "message": "请先登录教师账号。"}), 401)
        return payload, None

    @app.route("/api/auth/session", methods=["GET"])
    def auth_session():
        payload = session_payload()
        return jsonify({"success": True, "session": payload})

    @app.route("/api/auth/logout", methods=["POST"])
    def auth_logout():
        session.clear()
        return jsonify({"success": True, "message": "已退出登录。"})

    @app.route("/api/auth/student/register", methods=["POST"])
    def auth_student_register():
        data = request.json or {}
        result = auth_service.register_student(
            username=data.get("username") or "",
            password=data.get("password") or "",
            display_name=data.get("display_name") or "",
            level=data.get("level") or "beginner",
            language=data.get("language") or "python",
        )
        status_code = result.pop("status_code", 200)
        if result.get("success"):
            account = result.get("account") or {}
            session.clear()
            session["username"] = account.get("username")
            session["role"] = account.get("role")
            session["student_id"] = account.get("student_id") or ""
        return jsonify(result), status_code

    @app.route("/api/auth/student/login", methods=["POST"])
    def auth_student_login():
        data = request.json or {}
        result = auth_service.authenticate_student(
            username=data.get("username") or "",
            password=data.get("password") or "",
        )
        status_code = result.pop("status_code", 200)
        if result.get("success"):
            account = result.get("account") or {}
            session.clear()
            session["username"] = account.get("username")
            session["role"] = account.get("role")
            session["student_id"] = account.get("student_id") or ""
        return jsonify(result), status_code

    @app.route("/api/auth/teacher/login", methods=["POST"])
    def auth_teacher_login():
        data = request.json or {}
        result = auth_service.authenticate_teacher(
            username=data.get("username") or "",
            password=data.get("password") or "",
        )
        status_code = result.pop("status_code", 200)
        if result.get("success"):
            account = result.get("account") or {}
            session.clear()
            session["username"] = account.get("username")
            session["role"] = account.get("role")
        return jsonify(result), status_code

    @app.route("/api/chat", methods=["POST"])
    def chat():
        current_session, error = student_guard()
        if error:
            return error
        data = request.json or {}
        message = data.get("message")
        is_code = data.get("is_code", False)
        student_id = current_session.get("student_id") or ""
        session_id = data.get("session_id") or f"{student_id}_session"

        try:
            payload = chat_service.handle_chat(
                message=message or "",
                is_code=is_code,
                student_id=student_id,
                session_id=session_id,
            )
            return jsonify(payload)
        except Exception as exc:  # pragma: no cover - defensive API guard
            return jsonify({"response": f"系统错误: {exc}", "success": False})

    @app.route("/api/dashboard", methods=["GET"])
    def dashboard():
        current_session, error = student_guard()
        if error:
            return error
        student_id = current_session.get("student_id") or ""
        return jsonify(
            {
                "success": True,
                "student_id": student_id,
                "dashboard": student_service.build_dashboard(student_id),
                "student": {
                    "username": current_session.get("username"),
                    "display_name": current_session.get("display_name"),
                },
            }
        )

    @app.route("/api/chat/followups", methods=["POST"])
    def chat_followups():
        current_session, error = student_guard()
        if error:
            return error
        data = request.json or {}
        try:
            payload = followup_service.suggest_followups(
                student_message=data.get("student_message") or "",
                assistant_message=data.get("assistant_message") or "",
                mode=data.get("mode") or "chat",
                assignment_title=data.get("assignment_title") or "",
                assignment_key=data.get("assignment_key") or "",
                language=data.get("language") or "",
                recent_evaluation=data.get("recent_evaluation") or {},
            )
            return jsonify(payload)
        except Exception as exc:  # pragma: no cover - defensive API guard
            return jsonify({"success": False, "suggestions": [], "message": f"followup error: {exc}"}), 500

    @app.route("/api/assignments/submit", methods=["POST"])
    def submit_assignment():
        current_session, error = student_guard()
        if error:
            return error
        data = request.json or {}
        student_id = current_session.get("student_id") or ""
        result = assignment_service.submit_assignment(
            student_id=student_id,
            assignment_id=data.get("assignment_id") or "",
            title=data.get("title") or "",
            submission_content=data.get("submission_content") or "",
        )
        status_code = result.pop("status_code", 200)
        return jsonify(result), status_code

    @app.route("/api/assignments", methods=["GET"])
    def list_assignments():
        current_session, error = student_guard()
        if error:
            return error
        student_id = current_session.get("student_id") or ""
        return jsonify(assignment_service.list_assignments(student_id=student_id))

    @app.route("/api/assignments/detail", methods=["GET"])
    def assignment_detail():
        current_session, error = student_guard()
        if error:
            return error
        student_id = current_session.get("student_id") or ""
        result = assignment_service.get_assignment_detail(
            student_id=student_id,
            assignment_id=request.args.get("assignment_id") or "",
            title=request.args.get("title") or "",
        )
        status_code = result.pop("status_code", 200)
        return jsonify(result), status_code

    @app.route("/api/assignments/history", methods=["GET"])
    def assignment_history():
        current_session, error = student_guard()
        if error:
            return error
        student_id = current_session.get("student_id") or ""
        result = assignment_service.get_assignment_history(
            student_id=student_id,
            assignment_id=request.args.get("assignment_id") or "",
            title=request.args.get("title") or "",
        )
        status_code = result.pop("status_code", 200)
        return jsonify(result), status_code

    @app.route("/api/teacher/evaluation-configs", methods=["GET"])
    def teacher_evaluation_configs():
        _, error = teacher_guard()
        if error:
            return error
        return jsonify(assignment_service.list_evaluation_configs())

    @app.route("/api/teacher/evaluation-config", methods=["GET"])
    def teacher_evaluation_config():
        _, error = teacher_guard()
        if error:
            return error
        result = assignment_service.get_evaluation_config(
            assignment_key=request.args.get("assignment_key") or "",
            title=request.args.get("title") or "",
        )
        status_code = result.pop("status_code", 200)
        return jsonify(result), status_code

    @app.route("/api/teacher/evaluation-config", methods=["POST"])
    def update_teacher_evaluation_config():
        current_session, error = teacher_guard()
        if error:
            return error
        data = request.json or {}
        result = assignment_service.update_evaluation_config(
            assignment_key=data.get("assignment_key") or "",
            title=data.get("title") or "",
            payload=data.get("config") or {},
            updated_by=current_session.get("username") or "teacher_api",
        )
        status_code = result.pop("status_code", 200)
        return jsonify(result), status_code

    @app.route("/api/debug/learning_progress", methods=["GET"])
    def debug_learning_progress():
        current_session, error = student_guard()
        if error:
            return error
        student_id = current_session.get("student_id") or ""
        payload = student_service.get_learning_progress_debug(student_id)
        return jsonify({"success": True, **payload})

    @app.route("/")
    def index():
        return send_from_directory(static_dir, "index.html")

    @app.route("/teacher")
    def teacher_page():
        return send_from_directory(static_dir, "teacher.html")

    @app.route("/<path:path>")
    def static_file(path: str):
        return send_from_directory(static_dir, path)
