# 苏格拉底式 AI 编程老师核心模块 - 纯本地版本

import json
import os
import requests
from typing import Dict, List, Optional, Any
from config.agent_config import AgentConfig

class SocraticAgent:
    """苏格拉底式AI编程老师核心类 - 使用Ollama本地模型"""
    
    def __init__(self):
        """初始化Agent"""
        self.config = AgentConfig()
        self.session_history: List[Dict[str, str]] = []
        self.current_student_level: Optional[str] = None
        self.current_language: Optional[str] = None
        self.student_progress: Dict[str, Any] = {
            'total_sessions': 0,
            'total_questions': 0,
            'total_code_reviews': 0,
            'topics_covered': set(),
            'improvements': []
        }
    
    def process_message(self, message: str, is_code: bool = False) -> str:
        """处理学生消息
        
        Args:
            message: 学生消息
            is_code: 是否为代码
            
        Returns:
            Agent响应
        """
        message = (message or "").strip()

        # 记录消息到会话历史
        self.session_history.append({"role": "student", "content": message})

        # 首次交互：只有在“问候/开始”这类输入时才返回问候语。
        # 前端已在本地完成引导时，首条真正发送到后端的消息往往是具体问题，
        # 不应被误判为需要再次输出初始问候。
        if len(self.session_history) == 1:
            normalized = message.lower()
            greeting_triggers = {
                "你好", "您好", "嗨", "hi", "hello",
                "开始", "start", "进入", "进入学习", "帮助", "help",
            }
            if normalized in greeting_triggers or any(t in normalized for t in ["你好", "您好", "嗨", "hello", "hi"]):
                return self._handle_initial_greeting()
        
        # 处理代码提交
        if is_code:
            return self._handle_code_submission(message)
        
        # 处理普通消息
        return self._handle_general_message(message)
    
    def _handle_initial_greeting(self) -> str:
        """处理初始问候"""
        greeting = self.config.get_initial_greeting()
        self.session_history.append({"role": "teacher", "content": greeting})
        return greeting
    
    def _handle_code_submission(self, code: str) -> str:
        """处理代码提交
        
        Args:
            code: 学生提交的代码
            
        Returns:
            苏格拉底式分析和反馈
        """
        # 使用Ollama本地模型分析代码
        try:
            return self._handle_code_submission_ollama(code)
        except Exception as e:
            print(f"Ollama代码分析失败：{str(e)}")
        
        # 回退到本地分析
        return self._handle_code_submission_local(code)
    
    def _handle_code_submission_ollama(self, code: str) -> str:
        """使用Ollama本地模型处理代码提交"""
        print("开始调用Ollama本地模型分析代码...")
        
        prompt = f"""你是一位拥有15年全栈开发经验和10年编程教学经验的资深编程导师。
你采用苏格拉底式教学方法，通过引导式提问帮助学生发现代码问题，培养独立思考能力。

请分析以下代码，然后通过引导式提问帮助学生发现问题：

```python
{code}
```

请按照以下格式输出：
1. 代码亮点：指出代码中的优点
2. 思考问题：提出2-3个引导性问题
3. 改进建议：给出具体的改进建议
4. 下一步：鼓励学生重新实现

请用中文回答。"""
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "deepseek-r1:14b",
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.7}
            },
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            feedback = data.get("response", "")
            if feedback:
                print(f"Ollama代码分析响应成功")
                self.student_progress['total_code_reviews'] += 1
                self.session_history.append({"role": "teacher", "content": feedback})
                return feedback
        
        raise Exception(f"Ollama API返回异常: status={response.status_code}")
    
    def _handle_code_submission_local(self, code: str) -> str:
        """使用本地分析处理代码提交"""
        analysis = self._analyze_code(code)
        feedback = self._generate_socratic_feedback(analysis)
        self.student_progress['total_code_reviews'] += 1
        self.session_history.append({"role": "teacher", "content": feedback})
        return feedback
    
    def _analyze_code(self, code: str) -> Dict[str, Any]:
        """分析代码"""
        analysis = {
            'correctness': self._check_correctness(code),
            'efficiency': self._check_efficiency(code),
            'readability': self._check_readability(code),
            'maintainability': self._check_maintainability(code),
            'security': self._check_security(code),
            'highlights': self._identify_highlights(code),
            'issues': self._identify_issues(code)
        }
        return analysis
    
    def _check_correctness(self, code: str) -> Dict[str, Any]:
        issues = []
        if 'import' in code and 'import ' not in code:
            issues.append('可能存在导入语句语法问题')
        if 'def' in code and 'def ' not in code:
            issues.append('可能存在函数定义语法问题')
        return {'status': 'success' if not issues else 'error', 'issues': issues}
    
    def _check_efficiency(self, code: str) -> Dict[str, Any]:
        issues = []
        if code.count('for') > 2:
            issues.append('可能存在嵌套循环过多的问题，考虑优化')
        if code.count('=') > code.count('def') * 3:
            issues.append('可能存在重复计算，考虑使用变量缓存')
        return {'status': 'good' if not issues else 'warning', 'issues': issues}
    
    def _check_readability(self, code: str) -> Dict[str, Any]:
        issues = []
        if '#' not in code and '//' not in code:
            issues.append('代码缺乏注释，建议添加说明')
        if 'var ' in code or 'int ' in code:
            issues.append('变量命名可能不够清晰，建议使用有意义的名称')
        return {'status': 'good' if not issues else 'warning', 'issues': issues}
    
    def _check_maintainability(self, code: str) -> Dict[str, Any]:
        issues = []
        lines = code.split('\n')
        function_lines = 0
        in_function = False
        for line in lines:
            if 'def ' in line or 'function ' in line:
                in_function = True
                function_lines = 0
            elif in_function and (line.strip() == '' or line.strip().startswith('#')):
                pass
            elif in_function and (line.strip().startswith('}') or line.strip().endswith(':')):
                if function_lines > 30:
                    issues.append('函数过长，建议拆分为多个函数')
                in_function = False
            elif in_function:
                function_lines += 1
        return {'status': 'good' if not issues else 'warning', 'issues': issues}
    
    def _check_security(self, code: str) -> Dict[str, Any]:
        issues = []
        if 'SELECT' in code and 'input' in code:
            issues.append('可能存在SQL注入风险，建议使用参数化查询')
        if 'innerHTML' in code or 'document.write' in code:
            issues.append('可能存在XSS风险，建议进行输入验证')
        return {'status': 'safe' if not issues else 'danger', 'issues': issues}
    
    def _identify_highlights(self, code: str) -> List[str]:
        highlights = []
        if 'try:' in code and 'except:' in code:
            highlights.append('使用了异常处理，提高了代码的健壮性')
        if 'def ' in code or 'function ' in code:
            highlights.append('使用了函数封装，提高了代码的模块化程度')
        if '#' in code or '//' in code:
            highlights.append('添加了注释，提高了代码的可读性')
        return highlights
    
    def _identify_issues(self, code: str) -> List[str]:
        issues = []
        correctness = self._check_correctness(code)
        efficiency = self._check_efficiency(code)
        readability = self._check_readability(code)
        maintainability = self._check_maintainability(code)
        security = self._check_security(code)
        issues.extend(correctness['issues'])
        issues.extend(efficiency['issues'])
        issues.extend(readability['issues'])
        issues.extend(maintainability['issues'])
        issues.extend(security['issues'])
        return issues
    
    def _generate_socratic_feedback(self, analysis: Dict[str, Any]) -> str:
        feedback = []
        if analysis['highlights']:
            feedback.append("### 代码亮点")
            for highlight in analysis['highlights']:
                feedback.append(f"- {highlight}")
            feedback.append("")
        if analysis['issues']:
            feedback.append("### 思考问题")
            for issue in analysis['issues'][:3]:
                if '语法' in issue:
                    feedback.append("- 你注意到代码中可能存在语法问题了吗？具体是哪里？")
                elif '效率' in issue:
                    feedback.append("- 你觉得这段代码的执行效率如何？有什么可以优化的地方？")
                elif '可读性' in issue:
                    feedback.append("- 你认为这段代码的可读性怎么样？如何让它更易读？")
                elif '维护性' in issue:
                    feedback.append("- 如果这段代码需要扩展，你会怎么做？")
                elif '安全' in issue:
                    feedback.append("- 你考虑过代码的安全性吗？可能存在什么安全风险？")
                else:
                    feedback.append("- 你觉得这段代码还有什么可以改进的地方？")
            feedback.append("")
        feedback.append("### 改进建议")
        if analysis['correctness']['issues']:
            feedback.append("- 检查并修复语法错误，确保代码能正常运行")
        if analysis['efficiency']['issues']:
            feedback.append("- 优化算法，减少时间复杂度")
        if analysis['readability']['issues']:
            feedback.append("- 添加注释，使用有意义的变量名")
        if analysis['maintainability']['issues']:
            feedback.append("- 拆分长函数，提高代码的模块化程度")
        if analysis['security']['issues']:
            feedback.append("- 加强输入验证，防止安全漏洞")
        feedback.append("")
        feedback.append("### 下一步")
        feedback.append("请根据以上问题思考并修改代码，然后重新提交给我。我们一起探讨如何让代码变得更好！")
        return '\n'.join(feedback)
    
    def _handle_general_message(self, message: str) -> str:
        """处理普通消息 - 优先使用Ollama本地模型"""
        print(f"处理普通消息：{message}")
        
        # 优先使用 Ollama 本地模型
        print("尝试使用 Ollama 本地模型...")
        try:
            return self._handle_general_message_ollama(message)
        except Exception as e:
            print(f"Ollama API 调用失败：{str(e)}")
        
        # 回退到本地处理
        print("回退到本地处理")
        return self._handle_general_message_local(message)
    
    def _handle_general_message_ollama(self, message: str) -> str:
        """使用Ollama本地模型处理普通消息"""
        print("开始调用 Ollama 本地模型...")
        
        prompt = f"""你是一位拥有15年全栈开发经验和10年编程教学经验的资深编程导师。
你采用苏格拉底式教学方法，通过引导式提问帮助学生发现代码问题，培养独立思考能力。

请根据以下学生消息，给出苏格拉底式的回应：

{message}

请保持友好、耐心的语气，通过提问引导学生思考，而不是直接给出答案。
请用中文回答，回答要简洁明了，不要超过200字。"""
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "deepseek-r1:14b",
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.7}
            },
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            feedback = data.get("response", "")
            if feedback:
                print(f"Ollama 响应成功")
                self.session_history.append({"role": "teacher", "content": feedback})
                return feedback
        
        raise Exception(f"Ollama API 返回异常: status={response.status_code}")
    
    def _handle_general_message_local(self, message: str) -> str:
        """使用本地处理普通消息"""
        original_message = message
        message = message.lower()
        
        if message == '初学者':
            self.current_student_level = 'beginner'
            return "好的，我了解你是初学者。我会根据你的水平调整教学内容和难度，从基础概念开始，循序渐进地帮助你学习。"
        elif message == '有一定基础':
            self.current_student_level = 'intermediate'
            return "好的，我了解你有一定的编程基础。我会根据你的水平提供适合的学习内容，帮助你巩固基础并逐步提升。"
        elif message == '进阶':
            self.current_student_level = 'advanced'
            return "好的，我了解你是进阶学习者。我会为你提供更深入的内容和挑战，帮助你进一步提升编程技能。"
        elif message == 'python':
            self.current_language = 'python'
            return "好的，我知道你正在学习Python。Python是一种非常适合初学者的语言，我们可以从基础语法开始，逐步深入到面向对象编程、数据结构和算法等内容。"
        elif message == 'java':
            self.current_language = 'java'
            return "好的，我知道你正在学习Java。Java是一种面向对象的编程语言，广泛应用于企业级应用开发。我们可以从Java的基础语法、面向对象编程概念开始学习。"
        elif message == 'javascript':
            self.current_language = 'javascript'
            return "好的，我知道你正在学习JavaScript。JavaScript是Web前端开发的核心语言，我们可以从基础语法、DOM操作开始，逐步学习现代JavaScript框架。"
        elif message == '其他':
            self.current_language = 'other'
            return "好的，我了解你正在学习其他编程语言。我们可以一起探讨相关的问题。"
        elif message == '了解基础语法':
            self.current_goal = 'basic_syntax'
            return "好的，了解基础语法是学习编程的重要一步。我们可以从基本概念开始，逐步深入。"
        elif message == '学习面向对象编程':
            self.current_goal = 'oop'
            return "好的，面向对象编程是现代编程语言的核心概念。我们可以从类、对象、继承等基本概念开始学习。"
        elif message == '调试代码问题':
            self.current_goal = 'debugging'
            return "好的，调试是编程中非常重要的技能。我们可以学习如何定位和解决代码中的问题。"
        elif message == '其他问题':
            self.current_goal = 'other'
            return "好的，你可以随时告诉我你想了解的内容，我会通过引导式提问帮助你。"
        else:
            return "感谢你的分享！为了更好地帮助你，我想了解：\n\n1. 你目前在学习什么编程语言？\n2. 你的编程水平如何？（初学者/有一定基础/进阶）\n3. 今天有什么我可以帮助你的吗？"
    
    def get_session_history(self) -> List[Dict[str, str]]:
        """获取会话历史"""
        return self.session_history
    
    def get_student_progress(self) -> Dict[str, Any]:
        """获取学生学习进度"""
        return self.student_progress
    
    def reset_session(self):
        """重置会话"""
        self.session_history = []
        self.student_progress['total_sessions'] += 1
