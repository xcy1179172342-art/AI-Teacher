# 数据存储模块

import sqlite3
import json
from typing import Dict, List, Any, Optional
from datetime import datetime

class DataStore:
    """数据存储管理"""
    
    def __init__(self, db_path: str = 'ai_teacher.db'):
        """初始化数据存储
        
        Args:
            db_path: 数据库路径
        """
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建学生表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT UNIQUE,
                name TEXT,
                email TEXT,
                level TEXT,
                language TEXT,
                created_at TEXT,
                last_active TEXT,
                metadata TEXT
            )
        ''')
        
        # 创建作业表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assignment_id TEXT UNIQUE,
                student_id TEXT,
                title TEXT,
                description TEXT,
                status TEXT,
                due_date TEXT,
                submitted_at TEXT,
                grade TEXT,
                feedback TEXT,
                created_at TEXT,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        ''')
        
        # 创建学习进度表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS learning_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT,
                topic TEXT,
                progress INTEGER,
                last_updated TEXT,
                metadata TEXT,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        ''')
        
        # 创建代码分析记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS code_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id TEXT UNIQUE,
                student_id TEXT,
                session_id TEXT,
                code TEXT,
                analysis_result TEXT,
                language TEXT,
                created_at TEXT,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assignment_submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                submission_id TEXT UNIQUE,
                assignment_id TEXT,
                student_id TEXT,
                title TEXT,
                submission_content TEXT,
                status TEXT,
                submitted_at TEXT,
                metadata TEXT,
                FOREIGN KEY (assignment_id) REFERENCES assignments (assignment_id),
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS submission_evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                evaluation_id TEXT UNIQUE,
                submission_id TEXT,
                assignment_id TEXT,
                student_id TEXT,
                score REAL,
                max_score REAL,
                passed INTEGER,
                summary TEXT,
                feedback TEXT,
                rubric TEXT,
                evaluation_result TEXT,
                evaluated_at TEXT,
                FOREIGN KEY (submission_id) REFERENCES assignment_submissions (submission_id),
                FOREIGN KEY (assignment_id) REFERENCES assignments (assignment_id),
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assignment_evaluation_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assignment_key TEXT UNIQUE,
                title TEXT,
                config_json TEXT,
                updated_by TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS auth_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password_hash TEXT,
                role TEXT,
                display_name TEXT,
                linked_student_id TEXT,
                created_at TEXT,
                last_login_at TEXT,
                metadata TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _connect(self) -> sqlite3.Connection:
        """连接数据库
        
        Returns:
            数据库连接
        """
        return sqlite3.connect(self.db_path)

    # 账号管理
    def add_auth_account(
        self,
        username: str,
        password_hash: str,
        role: str,
        display_name: str = "",
        linked_student_id: str = "",
        metadata: Dict[str, Any] = None,
    ) -> bool:
        try:
            conn = self._connect()
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute(
                '''
                INSERT INTO auth_accounts (
                    username, password_hash, role, display_name,
                    linked_student_id, created_at, last_login_at, metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                (
                    username,
                    password_hash,
                    role,
                    display_name,
                    linked_student_id,
                    now,
                    None,
                    json.dumps(metadata or {}, ensure_ascii=False),
                ),
            )
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False

    def get_auth_account(self, username: str) -> Optional[Dict[str, Any]]:
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute(
                '''
                SELECT * FROM auth_accounts WHERE username = ?
                ''',
                (username,),
            )
            row = cursor.fetchone()
            conn.close()
            if not row:
                return None
            return {
                'id': row[0],
                'username': row[1],
                'password_hash': row[2],
                'role': row[3],
                'display_name': row[4],
                'linked_student_id': row[5],
                'created_at': row[6],
                'last_login_at': row[7],
                'metadata': json.loads(row[8] or '{}'),
            }
        except Exception:
            return None

    def update_auth_account_login(self, username: str) -> bool:
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute(
                '''
                UPDATE auth_accounts
                SET last_login_at = ?
                WHERE username = ?
                ''',
                (datetime.now().isoformat(), username),
            )
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False

    def list_auth_accounts(self, role: str = None) -> List[Dict[str, Any]]:
        try:
            conn = self._connect()
            cursor = conn.cursor()
            if role:
                cursor.execute(
                    '''
                    SELECT * FROM auth_accounts
                    WHERE role = ?
                    ORDER BY created_at DESC
                    ''',
                    (role,),
                )
            else:
                cursor.execute('SELECT * FROM auth_accounts ORDER BY created_at DESC')
            rows = cursor.fetchall()
            conn.close()
            return [
                {
                    'id': row[0],
                    'username': row[1],
                    'password_hash': row[2],
                    'role': row[3],
                    'display_name': row[4],
                    'linked_student_id': row[5],
                    'created_at': row[6],
                    'last_login_at': row[7],
                    'metadata': json.loads(row[8] or '{}'),
                }
                for row in rows
            ]
        except Exception:
            return []
    
    # 学生管理
    def add_student(self, student_id: str, name: str, email: str, level: str, language: str, metadata: Dict[str, Any] = None) -> bool:
        """添加学生
        
        Args:
            student_id: 学生ID
            name: 学生姓名
            email: 学生邮箱
            level: 学生水平
            language: 编程语言
            metadata: 元数据
            
        Returns:
            是否添加成功
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO students (student_id, name, email, level, language, created_at, last_active, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                student_id,
                name,
                email,
                level,
                language,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                json.dumps(metadata or {})
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False
    
    def get_student(self, student_id: str) -> Optional[Dict[str, Any]]:
        """获取学生信息
        
        Args:
            student_id: 学生ID
            
        Returns:
            学生信息，如果不存在返回None
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM students WHERE student_id = ?
            ''', (student_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'id': row[0],
                    'student_id': row[1],
                    'name': row[2],
                    'email': row[3],
                    'level': row[4],
                    'language': row[5],
                    'created_at': row[6],
                    'last_active': row[7],
                    'metadata': json.loads(row[8])
                }
            return None
        except Exception:
            return None
    
    def update_student(self, student_id: str, updates: Dict[str, Any]) -> bool:
        """更新学生信息
        
        Args:
            student_id: 学生ID
            updates: 更新内容
            
        Returns:
            是否更新成功
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            # 构建更新语句
            set_clauses = []
            values = []
            
            for key, value in updates.items():
                if key in ['name', 'email', 'level', 'language', 'metadata']:
                    if key == 'metadata':
                        set_clauses.append(f"{key} = ?")
                        values.append(json.dumps(value))
                    else:
                        set_clauses.append(f"{key} = ?")
                        values.append(value)
            
            if not set_clauses:
                return False
            
            set_clauses.append("last_active = ?")
            values.append(datetime.now().isoformat())
            values.append(student_id)
            
            query = f"""
                UPDATE students
                SET {', '.join(set_clauses)}
                WHERE student_id = ?
            """
            
            cursor.execute(query, values)
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False
    
    def delete_student(self, student_id: str) -> bool:
        """删除学生
        
        Args:
            student_id: 学生ID
            
        Returns:
            是否删除成功
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            # 开始事务
            conn.execute('BEGIN TRANSACTION')
            
            # 删除相关记录
            cursor.execute('DELETE FROM learning_progress WHERE student_id = ?', (student_id,))
            cursor.execute('DELETE FROM assignments WHERE student_id = ?', (student_id,))
            cursor.execute('DELETE FROM code_analyses WHERE student_id = ?', (student_id,))
            cursor.execute('DELETE FROM students WHERE student_id = ?', (student_id,))
            
            conn.commit()
            conn.close()
            return True
        except Exception:
            conn.rollback()
            conn.close()
            return False

    def update_auth_account_credentials(
        self,
        username: str,
        *,
        password_hash: str = None,
        display_name: str = None,
        linked_student_id: str = None,
        metadata: Dict[str, Any] = None,
    ) -> bool:
        try:
            updates = []
            values = []
            if password_hash is not None:
                updates.append("password_hash = ?")
                values.append(password_hash)
            if display_name is not None:
                updates.append("display_name = ?")
                values.append(display_name)
            if linked_student_id is not None:
                updates.append("linked_student_id = ?")
                values.append(linked_student_id)
            if metadata is not None:
                updates.append("metadata = ?")
                values.append(json.dumps(metadata, ensure_ascii=False))

            if not updates:
                return True

            conn = self._connect()
            cursor = conn.cursor()
            values.append(username)
            cursor.execute(
                f'''
                UPDATE auth_accounts
                SET {", ".join(updates)}
                WHERE username = ?
                ''',
                tuple(values),
            )
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False
    
    def list_students(self) -> List[Dict[str, Any]]:
        """列出所有学生
        
        Returns:
            学生列表
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM students ORDER BY created_at DESC')
            rows = cursor.fetchall()
            conn.close()
            
            students = []
            for row in rows:
                students.append({
                    'id': row[0],
                    'student_id': row[1],
                    'name': row[2],
                    'email': row[3],
                    'level': row[4],
                    'language': row[5],
                    'created_at': row[6],
                    'last_active': row[7],
                    'metadata': json.loads(row[8])
                })
            return students
        except Exception:
            return []
    
    # 作业管理
    def add_assignment(self, assignment_id: str, student_id: str, title: str, description: str, due_date: str) -> bool:
        """添加作业
        
        Args:
            assignment_id: 作业ID
            student_id: 学生ID
            title: 作业标题
            description: 作业描述
            due_date: 截止日期
            
        Returns:
            是否添加成功
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO assignments (assignment_id, student_id, title, description, status, due_date, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                assignment_id,
                student_id,
                title,
                description,
                'pending',
                due_date,
                datetime.now().isoformat()
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False
    
    def get_assignment(self, assignment_id: str) -> Optional[Dict[str, Any]]:
        """获取作业信息
        
        Args:
            assignment_id: 作业ID
            
        Returns:
            作业信息，如果不存在返回None
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM assignments WHERE assignment_id = ?
            ''', (assignment_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'id': row[0],
                    'assignment_id': row[1],
                    'student_id': row[2],
                    'title': row[3],
                    'description': row[4],
                    'status': row[5],
                    'due_date': row[6],
                    'submitted_at': row[7],
                    'grade': row[8],
                    'feedback': row[9],
                    'created_at': row[10]
                }
            return None
        except Exception:
            return None
    
    def update_assignment(self, assignment_id: str, updates: Dict[str, Any]) -> bool:
        """更新作业信息
        
        Args:
            assignment_id: 作业ID
            updates: 更新内容
            
        Returns:
            是否更新成功
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            # 构建更新语句
            set_clauses = []
            values = []
            
            for key, value in updates.items():
                if key in ['title', 'description', 'status', 'due_date', 'submitted_at', 'grade', 'feedback']:
                    set_clauses.append(f"{key} = ?")
                    values.append(value)
            
            if not set_clauses:
                return False
            
            values.append(assignment_id)
            
            query = f"""
                UPDATE assignments
                SET {', '.join(set_clauses)}
                WHERE assignment_id = ?
            """
            
            cursor.execute(query, values)
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False
    
    def delete_assignment(self, assignment_id: str) -> bool:
        """删除作业
        
        Args:
            assignment_id: 作业ID
            
        Returns:
            是否删除成功
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM assignments WHERE assignment_id = ?', (assignment_id,))
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False
    
    def list_assignments(self, student_id: str = None) -> List[Dict[str, Any]]:
        """列出作业
        
        Args:
            student_id: 学生ID，不指定则列出所有作业
            
        Returns:
            作业列表
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            if student_id:
                cursor.execute('''
                    SELECT * FROM assignments WHERE student_id = ? ORDER BY due_date ASC
                ''', (student_id,))
            else:
                cursor.execute('SELECT * FROM assignments ORDER BY due_date ASC')
            
            rows = cursor.fetchall()
            conn.close()
            
            assignments = []
            for row in rows:
                assignments.append({
                    'id': row[0],
                    'assignment_id': row[1],
                    'student_id': row[2],
                    'title': row[3],
                    'description': row[4],
                    'status': row[5],
                    'due_date': row[6],
                    'submitted_at': row[7],
                    'grade': row[8],
                    'feedback': row[9],
                    'created_at': row[10]
                })
            return assignments
        except Exception:
            return []

    def add_assignment_submission(
        self,
        submission_id: str,
        assignment_id: str,
        student_id: str,
        title: str,
        submission_content: str = "",
        status: str = "submitted",
        metadata: Dict[str, Any] = None,
    ) -> bool:
        try:
            conn = self._connect()
            cursor = conn.cursor()

            cursor.execute(
                '''
                INSERT INTO assignment_submissions (
                    submission_id, assignment_id, student_id, title,
                    submission_content, status, submitted_at, metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                (
                    submission_id,
                    assignment_id,
                    student_id,
                    title,
                    submission_content,
                    status,
                    datetime.now().isoformat(),
                    json.dumps(metadata or {}),
                ),
            )

            conn.commit()
            conn.close()
            return True
        except Exception:
            return False

    def get_assignment_submissions(self, assignment_id: str = None, student_id: str = None) -> List[Dict[str, Any]]:
        try:
            conn = self._connect()
            cursor = conn.cursor()

            if assignment_id and student_id:
                cursor.execute(
                    '''
                    SELECT * FROM assignment_submissions
                    WHERE assignment_id = ? AND student_id = ?
                    ORDER BY submitted_at DESC
                    ''',
                    (assignment_id, student_id),
                )
            elif assignment_id:
                cursor.execute(
                    '''
                    SELECT * FROM assignment_submissions
                    WHERE assignment_id = ?
                    ORDER BY submitted_at DESC
                    ''',
                    (assignment_id,),
                )
            elif student_id:
                cursor.execute(
                    '''
                    SELECT * FROM assignment_submissions
                    WHERE student_id = ?
                    ORDER BY submitted_at DESC
                    ''',
                    (student_id,),
                )
            else:
                cursor.execute('SELECT * FROM assignment_submissions ORDER BY submitted_at DESC')

            rows = cursor.fetchall()
            conn.close()

            return [
                {
                    'id': row[0],
                    'submission_id': row[1],
                    'assignment_id': row[2],
                    'student_id': row[3],
                    'title': row[4],
                    'submission_content': row[5],
                    'status': row[6],
                    'submitted_at': row[7],
                    'metadata': json.loads(row[8]),
                }
                for row in rows
            ]
        except Exception:
            return []

    def add_submission_evaluation(
        self,
        evaluation_id: str,
        submission_id: str,
        assignment_id: str,
        student_id: str,
        score: float,
        max_score: float,
        passed: bool,
        summary: str,
        feedback: str,
        rubric: List[Dict[str, Any]],
        evaluation_result: Dict[str, Any],
    ) -> bool:
        try:
            conn = self._connect()
            cursor = conn.cursor()

            cursor.execute(
                '''
                INSERT INTO submission_evaluations (
                    evaluation_id, submission_id, assignment_id, student_id,
                    score, max_score, passed, summary, feedback, rubric,
                    evaluation_result, evaluated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                (
                    evaluation_id,
                    submission_id,
                    assignment_id,
                    student_id,
                    score,
                    max_score,
                    1 if passed else 0,
                    summary,
                    feedback,
                    json.dumps(rubric),
                    json.dumps(evaluation_result),
                    datetime.now().isoformat(),
                ),
            )

            conn.commit()
            conn.close()
            return True
        except Exception:
            return False

    def get_submission_evaluation(self, submission_id: str) -> Optional[Dict[str, Any]]:
        try:
            conn = self._connect()
            cursor = conn.cursor()

            cursor.execute(
                '''
                SELECT * FROM submission_evaluations
                WHERE submission_id = ?
                ORDER BY evaluated_at DESC
                LIMIT 1
                ''',
                (submission_id,),
            )

            row = cursor.fetchone()
            conn.close()
            if not row:
                return None

            return {
                'id': row[0],
                'evaluation_id': row[1],
                'submission_id': row[2],
                'assignment_id': row[3],
                'student_id': row[4],
                'score': row[5],
                'max_score': row[6],
                'passed': bool(row[7]),
                'summary': row[8],
                'feedback': row[9],
                'rubric': json.loads(row[10]),
                'evaluation_result': json.loads(row[11]),
                'evaluated_at': row[12],
            }
        except Exception:
            return None

    def get_submission_evaluations(self, assignment_id: str = None, student_id: str = None) -> List[Dict[str, Any]]:
        try:
            conn = self._connect()
            cursor = conn.cursor()

            if assignment_id and student_id:
                cursor.execute(
                    '''
                    SELECT * FROM submission_evaluations
                    WHERE assignment_id = ? AND student_id = ?
                    ORDER BY evaluated_at DESC
                    ''',
                    (assignment_id, student_id),
                )
            elif assignment_id:
                cursor.execute(
                    '''
                    SELECT * FROM submission_evaluations
                    WHERE assignment_id = ?
                    ORDER BY evaluated_at DESC
                    ''',
                    (assignment_id,),
                )
            elif student_id:
                cursor.execute(
                    '''
                    SELECT * FROM submission_evaluations
                    WHERE student_id = ?
                    ORDER BY evaluated_at DESC
                    ''',
                    (student_id,),
                )
            else:
                cursor.execute('SELECT * FROM submission_evaluations ORDER BY evaluated_at DESC')

            rows = cursor.fetchall()
            conn.close()

            return [
                {
                    'id': row[0],
                    'evaluation_id': row[1],
                    'submission_id': row[2],
                    'assignment_id': row[3],
                    'student_id': row[4],
                    'score': row[5],
                    'max_score': row[6],
                    'passed': bool(row[7]),
                    'summary': row[8],
                    'feedback': row[9],
                    'rubric': json.loads(row[10]),
                    'evaluation_result': json.loads(row[11]),
                    'evaluated_at': row[12],
                }
                for row in rows
            ]
        except Exception:
            return []
    
    # 学习进度管理
    def update_learning_progress(self, student_id: str, topic: str, progress: int, metadata: Dict[str, Any] = None) -> bool:
        """更新学习进度
        
        Args:
            student_id: 学生ID
            topic: 学习主题
            progress: 进度（0-100）
            metadata: 元数据
            
        Returns:
            是否更新成功
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            # 检查是否已存在
            cursor.execute('''
                SELECT id FROM learning_progress WHERE student_id = ? AND topic = ?
            ''', (student_id, topic))
            
            row = cursor.fetchone()
            
            if row:
                # 更新
                cursor.execute('''
                    UPDATE learning_progress
                    SET progress = ?, last_updated = ?, metadata = ?
                    WHERE id = ?
                ''', (
                    progress,
                    datetime.now().isoformat(),
                    json.dumps(metadata or {}),
                    row[0]
                ))
            else:
                # 插入
                cursor.execute('''
                    INSERT INTO learning_progress (student_id, topic, progress, last_updated, metadata)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    student_id,
                    topic,
                    progress,
                    datetime.now().isoformat(),
                    json.dumps(metadata or {})
                ))
            
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False
    
    def get_learning_progress(self, student_id: str, topic: str = None) -> List[Dict[str, Any]]:
        """获取学习进度
        
        Args:
            student_id: 学生ID
            topic: 学习主题，不指定则获取所有主题
            
        Returns:
            学习进度列表
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            if topic:
                cursor.execute('''
                    SELECT * FROM learning_progress WHERE student_id = ? AND topic = ?
                ''', (student_id, topic))
            else:
                cursor.execute('''
                    SELECT * FROM learning_progress WHERE student_id = ?
                ''', (student_id,))
            
            rows = cursor.fetchall()
            conn.close()
            
            progress_list = []
            for row in rows:
                progress_list.append({
                    'id': row[0],
                    'student_id': row[1],
                    'topic': row[2],
                    'progress': row[3],
                    'last_updated': row[4],
                    'metadata': json.loads(row[5])
                })
            return progress_list
        except Exception:
            return []
    
    # 代码分析记录
    def add_code_analysis(self, analysis_id: str, student_id: str, session_id: str, code: str, analysis_result: Dict[str, Any], language: str) -> bool:
        """添加代码分析记录
        
        Args:
            analysis_id: 分析ID
            student_id: 学生ID
            session_id: 会话ID
            code: 代码内容
            analysis_result: 分析结果
            language: 编程语言
            
        Returns:
            是否添加成功
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO code_analyses (analysis_id, student_id, session_id, code, analysis_result, language, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                analysis_id,
                student_id,
                session_id,
                code,
                json.dumps(analysis_result),
                language,
                datetime.now().isoformat()
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception:
            return False
    
    def get_code_analyses(self, student_id: str, session_id: str = None) -> List[Dict[str, Any]]:
        """获取代码分析记录
        
        Args:
            student_id: 学生ID
            session_id: 会话ID，不指定则获取所有
            
        Returns:
            代码分析记录列表
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            if session_id:
                cursor.execute('''
                    SELECT * FROM code_analyses WHERE student_id = ? AND session_id = ? ORDER BY created_at DESC
                ''', (student_id, session_id))
            else:
                cursor.execute('''
                    SELECT * FROM code_analyses WHERE student_id = ? ORDER BY created_at DESC
                ''', (student_id,))
            
            rows = cursor.fetchall()
            conn.close()
            
            analyses = []
            for row in rows:
                analyses.append({
                    'id': row[0],
                    'analysis_id': row[1],
                    'student_id': row[2],
                    'session_id': row[3],
                    'code': row[4],
                    'analysis_result': json.loads(row[5]),
                    'language': row[6],
                    'created_at': row[7]
                })
            return analyses
        except Exception:
            return []
    
    # 统计功能
    def get_student_statistics(self, student_id: str) -> Dict[str, Any]:
        """获取学生统计信息
        
        Args:
            student_id: 学生ID
            
        Returns:
            统计信息
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            # 作业统计
            cursor.execute('''
                SELECT COUNT(*) as total, 
                       SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                       SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending
                FROM assignments
                WHERE student_id = ?
            ''', (student_id,))
            assignment_stats = cursor.fetchone()
            
            # 代码分析统计
            cursor.execute('''
                SELECT COUNT(*) as total
                FROM code_analyses
                WHERE student_id = ?
            ''', (student_id,))
            code_analysis_stats = cursor.fetchone()
            
            # 学习进度统计
            cursor.execute('''
                SELECT AVG(progress) as avg_progress
                FROM learning_progress
                WHERE student_id = ?
            ''', (student_id,))
            progress_stats = cursor.fetchone()
            
            conn.close()

            completed_assignments = assignment_stats[1] if assignment_stats and assignment_stats[1] is not None else 0
            pending_assignments = assignment_stats[2] if assignment_stats and assignment_stats[2] is not None else 0
            total_code_analyses = code_analysis_stats[0] if code_analysis_stats and code_analysis_stats[0] is not None else 0
            average_progress = round(progress_stats[0], 2) if progress_stats and progress_stats[0] is not None else 0
            
            return {
                'total_assignments': assignment_stats[0] if assignment_stats else 0,
                'completed_assignments': completed_assignments,
                'pending_assignments': pending_assignments,
                'total_code_analyses': total_code_analyses,
                'average_progress': average_progress
            }
        except Exception:
            return {
                'total_assignments': 0,
                'completed_assignments': 0,
                'pending_assignments': 0,
                'total_code_analyses': 0,
                'average_progress': 0
            }

    def upsert_assignment_evaluation_config(
        self,
        assignment_key: str,
        title: str,
        config: Dict[str, Any],
        updated_by: str = 'system',
    ) -> bool:
        try:
            conn = self._connect()
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute(
                '''
                SELECT id FROM assignment_evaluation_configs
                WHERE assignment_key = ?
                ''',
                (assignment_key,),
            )
            existing = cursor.fetchone()

            if existing:
                cursor.execute(
                    '''
                    UPDATE assignment_evaluation_configs
                    SET title = ?, config_json = ?, updated_by = ?, updated_at = ?
                    WHERE assignment_key = ?
                    ''',
                    (
                        title,
                        json.dumps(config, ensure_ascii=False),
                        updated_by,
                        now,
                        assignment_key,
                    ),
                )
            else:
                cursor.execute(
                    '''
                    INSERT INTO assignment_evaluation_configs (
                        assignment_key, title, config_json, updated_by, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    ''',
                    (
                        assignment_key,
                        title,
                        json.dumps(config, ensure_ascii=False),
                        updated_by,
                        now,
                        now,
                    ),
                )

            conn.commit()
            conn.close()
            return True
        except Exception:
            return False

    def get_assignment_evaluation_config(self, assignment_key: str) -> Optional[Dict[str, Any]]:
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute(
                '''
                SELECT * FROM assignment_evaluation_configs
                WHERE assignment_key = ?
                ''',
                (assignment_key,),
            )
            row = cursor.fetchone()
            conn.close()
            if not row:
                return None

            return {
                'id': row[0],
                'assignment_key': row[1],
                'title': row[2],
                'config': json.loads(row[3]),
                'updated_by': row[4],
                'created_at': row[5],
                'updated_at': row[6],
            }
        except Exception:
            return None

    def list_assignment_evaluation_configs(self) -> List[Dict[str, Any]]:
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute(
                '''
                SELECT * FROM assignment_evaluation_configs
                ORDER BY assignment_key ASC
                '''
            )
            rows = cursor.fetchall()
            conn.close()
            return [
                {
                    'id': row[0],
                    'assignment_key': row[1],
                    'title': row[2],
                    'config': json.loads(row[3]),
                    'updated_by': row[4],
                    'created_at': row[5],
                    'updated_at': row[6],
                }
                for row in rows
            ]
        except Exception:
            return []
