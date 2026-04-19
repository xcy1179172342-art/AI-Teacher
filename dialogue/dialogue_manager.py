# 对话管理模块

from typing import Dict, List, Any, Optional
import json
from datetime import datetime

class DialogueManager:
    """对话管理器"""
    
    def __init__(self):
        """初始化对话管理器"""
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.max_history_size = 100
        self.session_timeout = 3600  # 1小时
    
    def create_session(self, session_id: str, student_info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """创建新会话
        
        Args:
            session_id: 会话ID
            student_info: 学生信息
            
        Returns:
            会话信息
        """
        session = {
            'session_id': session_id,
            'created_at': datetime.now().isoformat(),
            'last_active': datetime.now().isoformat(),
            'student_info': student_info or {},
            'history': [],
            'context': {},
            'status': 'active'
        }
        
        self.sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取会话
        
        Args:
            session_id: 会话ID
            
        Returns:
            会话信息，如果不存在返回None
        """
        if session_id not in self.sessions:
            return None
        
        # 检查会话是否超时
        session = self.sessions[session_id]
        last_active = datetime.fromisoformat(session['last_active'])
        if (datetime.now() - last_active).total_seconds() > self.session_timeout:
            session['status'] = 'timeout'
        
        return session
    
    def add_message(self, session_id: str, role: str, content: str, is_code: bool = False) -> Dict[str, Any]:
        """添加消息到会话
        
        Args:
            session_id: 会话ID
            role: 角色（student/teacher）
            content: 消息内容
            is_code: 是否为代码
            
        Returns:
            消息信息
        """
        if session_id not in self.sessions:
            self.create_session(session_id)
        
        message = {
            'id': f"msg_{datetime.now().timestamp()}",
            'role': role,
            'content': content,
            'is_code': is_code,
            'timestamp': datetime.now().isoformat()
        }
        
        session = self.sessions[session_id]
        session['history'].append(message)
        session['last_active'] = datetime.now().isoformat()
        
        # 限制历史记录大小
        if len(session['history']) > self.max_history_size:
            session['history'] = session['history'][-self.max_history_size:]
        
        return message
    
    def get_history(self, session_id: str, limit: int = None) -> List[Dict[str, Any]]:
        """获取会话历史
        
        Args:
            session_id: 会话ID
            limit: 限制返回的消息数量
            
        Returns:
            历史消息列表
        """
        session = self.get_session(session_id)
        if not session:
            return []
        
        history = session['history']
        if limit:
            return history[-limit:]
        return history
    
    def update_context(self, session_id: str, key: str, value: Any):
        """更新会话上下文
        
        Args:
            session_id: 会话ID
            key: 上下文键
            value: 上下文值
        """
        session = self.get_session(session_id)
        if session:
            session['context'][key] = value
            session['last_active'] = datetime.now().isoformat()
    
    def get_context(self, session_id: str, key: Optional[str] = None) -> Any:
        """获取会话上下文
        
        Args:
            session_id: 会话ID
            key: 上下文键，如果为None则返回整个上下文
            
        Returns:
            上下文值或整个上下文
        """
        session = self.get_session(session_id)
        if not session:
            return {} if key is None else None
        
        if key:
            return session['context'].get(key)
        return session['context']
    
    def end_session(self, session_id: str):
        """结束会话
        
        Args:
            session_id: 会话ID
        """
        if session_id in self.sessions:
            self.sessions[session_id]['status'] = 'ended'
            self.sessions[session_id]['last_active'] = datetime.now().isoformat()
    
    def delete_session(self, session_id: str):
        """删除会话
        
        Args:
            session_id: 会话ID
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """获取所有活跃会话
        
        Returns:
            活跃会话列表
        """
        active_sessions = []
        for session_id, session in self.sessions.items():
            if session['status'] == 'active':
                # 检查是否超时
                last_active = datetime.fromisoformat(session['last_active'])
                if (datetime.now() - last_active).total_seconds() <= self.session_timeout:
                    active_sessions.append(session)
        return active_sessions
    
    def get_session_statistics(self, session_id: str) -> Dict[str, Any]:
        """获取会话统计信息
        
        Args:
            session_id: 会话ID
            
        Returns:
            统计信息
        """
        session = self.get_session(session_id)
        if not session:
            return {}
        
        history = session['history']
        student_messages = [msg for msg in history if msg['role'] == 'student']
        teacher_messages = [msg for msg in history if msg['role'] == 'teacher']
        code_messages = [msg for msg in history if msg.get('is_code', False)]
        
        return {
            'total_messages': len(history),
            'student_messages': len(student_messages),
            'teacher_messages': len(teacher_messages),
            'code_submissions': len(code_messages),
            'session_duration': (datetime.now() - datetime.fromisoformat(session['created_at'])).total_seconds(),
            'last_message_time': session['last_active']
        }
    
    def export_session(self, session_id: str) -> str:
        """导出会话
        
        Args:
            session_id: 会话ID
            
        Returns:
            导出的会话数据（JSON格式）
        """
        session = self.get_session(session_id)
        if not session:
            return json.dumps({})
        
        return json.dumps(session, indent=2, ensure_ascii=False)
    
    def import_session(self, session_data: str) -> str:
        """导入会话
        
        Args:
            session_data: 会话数据（JSON格式）
            
        Returns:
            导入的会话ID
        """
        try:
            session = json.loads(session_data)
            session_id = session.get('session_id', f"session_{datetime.now().timestamp()}")
            
            # 验证会话数据
            required_fields = ['history', 'context', 'created_at']
            for field in required_fields:
                if field not in session:
                    session[field] = [] if field == 'history' else {}
            
            session['last_active'] = datetime.now().isoformat()
            session['status'] = 'active'
            
            self.sessions[session_id] = session
            return session_id
        except Exception as e:
            raise ValueError(f"导入会话失败: {str(e)}")
    
    def clear_expired_sessions(self):
        """清理过期会话"""
        expired_sessions = []
        for session_id, session in self.sessions.items():
            last_active = datetime.fromisoformat(session['last_active'])
            if (datetime.now() - last_active).total_seconds() > self.session_timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            self.delete_session(session_id)
    
    def get_context_summary(self, session_id: str) -> str:
        """获取上下文摘要
        
        Args:
            session_id: 会话ID
            
        Returns:
            上下文摘要
        """
        session = self.get_session(session_id)
        if not session:
            return ""
        
        context = session['context']
        summary_parts = []
        
        if context.get('student_level'):
            summary_parts.append(f"学生水平: {context['student_level']}")
        
        if context.get('student_language'):
            summary_parts.append(f"编程语言: {context['student_language']}")
        
        if context.get('current_topic'):
            summary_parts.append(f"当前话题: {context['current_topic']}")
        
        if context.get('learning_goals'):
            summary_parts.append(f"学习目标: {context['learning_goals']}")
        
        return '; '.join(summary_parts) if summary_parts else "无上下文信息"
    
    def detect_intent(self, message: str) -> str:
        """检测消息意图
        
        Args:
            message: 消息内容
            
        Returns:
            意图类型
        """
        message_lower = message.lower()
        
        # 代码相关意图
        if '```' in message or any(keyword in message_lower for keyword in ['code', '编程', '函数', '类', '算法']):
            return 'code_related'
        
        # 问题相关意图
        if any(keyword in message_lower for keyword in ['问题', '疑问', '如何', '为什么', '什么', '怎样']):
            return 'question'
        
        # 反馈相关意图
        if any(keyword in message_lower for keyword in ['谢谢', '感谢', '好的', '明白了', '懂了']):
            return 'feedback'
        
        # 问候相关意图
        if any(keyword in message_lower for keyword in ['你好', '嗨', '哈喽', '早上好', '下午好', '晚上好']):
            return 'greeting'
        
        # 默认意图
        return 'general'
    
    def generate_response_context(self, session_id: str) -> Dict[str, Any]:
        """生成响应上下文
        
        Args:
            session_id: 会话ID
            
        Returns:
            响应上下文
        """
        session = self.get_session(session_id)
        if not session:
            return {}
        
        history = session['history']
        context = session['context']
        
        # 最近的消息
        recent_messages = history[-5:] if len(history) > 5 else history
        
        # 学生信息
        student_info = session['student_info']
        
        return {
            'recent_messages': recent_messages,
            'student_info': student_info,
            'session_context': context,
            'session_statistics': self.get_session_statistics(session_id),
            'context_summary': self.get_context_summary(session_id)
        }
