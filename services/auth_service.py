from __future__ import annotations

from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

from storage.data_store import DataStore


class AuthService:
    """Simple session-oriented auth for students and teachers."""

    DEFAULT_TEACHER_USERNAME = "teacher"
    DEFAULT_TEACHER_PASSWORD = "123"
    DEFAULT_STUDENT_USERNAME = "student"
    DEFAULT_STUDENT_PASSWORD = "123"

    def __init__(self, store: DataStore):
        self.store = store
        self.ensure_default_accounts()

    def ensure_default_accounts(self) -> None:
        default_student_id = f"stu_{self.DEFAULT_STUDENT_USERNAME}"
        if not self.store.get_student(default_student_id):
            self.store.add_student(
                student_id=default_student_id,
                name="默认学生",
                email="student@student.local",
                level="beginner",
                language="python",
                metadata={"seed": True, "source": "default_student_account"},
            )

        teacher = self.store.get_auth_account(self.DEFAULT_TEACHER_USERNAME)
        if not teacher:
            self.store.add_auth_account(
                username=self.DEFAULT_TEACHER_USERNAME,
                password_hash=generate_password_hash(self.DEFAULT_TEACHER_PASSWORD),
                role="teacher",
                display_name="默认教师",
                metadata={"seed": True},
            )
        else:
            self.store.update_auth_account_credentials(
                self.DEFAULT_TEACHER_USERNAME,
                password_hash=generate_password_hash(self.DEFAULT_TEACHER_PASSWORD),
                display_name="默认教师",
                metadata={**teacher.get("metadata", {}), "seed": True},
            )

        student = self.store.get_auth_account(self.DEFAULT_STUDENT_USERNAME)
        if not student:
            self.store.add_auth_account(
                username=self.DEFAULT_STUDENT_USERNAME,
                password_hash=generate_password_hash(self.DEFAULT_STUDENT_PASSWORD),
                role="student",
                display_name="默认学生",
                linked_student_id=default_student_id,
                metadata={"seed": True},
            )
        else:
            self.store.update_auth_account_credentials(
                self.DEFAULT_STUDENT_USERNAME,
                password_hash=generate_password_hash(self.DEFAULT_STUDENT_PASSWORD),
                display_name="默认学生",
                linked_student_id=default_student_id,
                metadata={**student.get("metadata", {}), "seed": True},
            )

    def register_student(
        self,
        *,
        username: str,
        password: str,
        display_name: str = "",
        level: str = "beginner",
        language: str = "python",
    ) -> dict:
        normalized_username = (username or "").strip().lower()
        normalized_display = (display_name or "").strip() or normalized_username
        if len(normalized_username) < 3:
            return {"success": False, "message": "学生账号至少需要 3 个字符。", "status_code": 400}
        if len(password or "") < 4:
            return {"success": False, "message": "学生密码至少需要 4 个字符。", "status_code": 400}
        if self.store.get_auth_account(normalized_username):
            return {"success": False, "message": "这个学生账号已存在。", "status_code": 409}

        student_id = f"stu_{normalized_username}"
        created_student = self.store.add_student(
            student_id=student_id,
            name=normalized_display,
            email=f"{normalized_username}@student.local",
            level=level,
            language=language,
            metadata={"source": "student_register"},
        )
        if not created_student:
            return {"success": False, "message": "学生资料创建失败。", "status_code": 500}

        created_account = self.store.add_auth_account(
            username=normalized_username,
            password_hash=generate_password_hash(password),
            role="student",
            display_name=normalized_display,
            linked_student_id=student_id,
            metadata={"source": "student_register"},
        )
        if not created_account:
            return {"success": False, "message": "学生账号创建失败。", "status_code": 500}

        return {
            "success": True,
            "message": "学生账号创建成功。",
            "account": {
                "username": normalized_username,
                "role": "student",
                "display_name": normalized_display,
                "student_id": student_id,
            },
            "status_code": 201,
        }

    def authenticate_student(self, username: str, password: str) -> dict:
        return self._authenticate(username=username, password=password, expected_role="student")

    def authenticate_teacher(self, username: str, password: str) -> dict:
        return self._authenticate(username=username, password=password, expected_role="teacher")

    def build_session_payload(self, account: Optional[dict]) -> dict:
        if not account:
            return {"authenticated": False}
        return {
            "authenticated": True,
            "username": account["username"],
            "role": account["role"],
            "display_name": account.get("display_name") or account["username"],
            "student_id": account.get("linked_student_id") or "",
        }

    def _authenticate(self, *, username: str, password: str, expected_role: str) -> dict:
        normalized_username = (username or "").strip().lower()
        account = self.store.get_auth_account(normalized_username)
        if not account or account.get("role") != expected_role:
            return {"success": False, "message": "账号或密码错误。", "status_code": 401}
        if not check_password_hash(account.get("password_hash") or "", password or ""):
            return {"success": False, "message": "账号或密码错误。", "status_code": 401}

        self.store.update_auth_account_login(normalized_username)
        return {
            "success": True,
            "message": "登录成功。",
            "account": {
                "username": account["username"],
                "role": account["role"],
                "display_name": account.get("display_name") or account["username"],
                "student_id": account.get("linked_student_id") or "",
            },
            "status_code": 200,
        }
