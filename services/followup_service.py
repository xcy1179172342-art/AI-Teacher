from __future__ import annotations

import json
import re
from typing import Any, Dict, List

import requests


class FollowupSuggestionService:
    """Generate likely next student questions via rules plus optional LLM refinement."""

    def __init__(
        self,
        *,
        ollama_url: str = "http://localhost:11434/api/generate",
        ollama_model: str = "deepseek-r1:14b",
    ):
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        self._ollama_checked = False
        self._ollama_available = False

    def suggest_followups(
        self,
        *,
        student_message: str = "",
        assistant_message: str = "",
        mode: str = "chat",
        assignment_title: str = "",
        assignment_key: str = "",
        language: str = "",
        recent_evaluation: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        context = {
            "student_message": (student_message or "").strip(),
            "assistant_message": (assistant_message or "").strip(),
            "mode": (mode or "chat").strip(),
            "assignment_title": (assignment_title or "").strip(),
            "assignment_key": (assignment_key or "").strip(),
            "language": (language or "").strip(),
            "recent_evaluation": recent_evaluation or {},
        }

        rule_suggestions = self._rule_suggestions(context)
        llm_suggestions = self._llm_refine(context, rule_suggestions)
        suggestions = self._dedupe_suggestions(llm_suggestions or rule_suggestions)

        return {
            "success": True,
            "suggestions": suggestions[:2],
            "source": "llm_refined" if llm_suggestions else "rule_based",
        }

    def _rule_suggestions(self, context: Dict[str, Any]) -> List[str]:
        source = f"{context['student_message']}\n{context['assistant_message']}".lower()
        mode = context["mode"]
        language = context["language"].lower()
        assignment_key = context["assignment_key"].lower()
        weak_dims = self._weak_dimensions(context.get("recent_evaluation") or {})

        if weak_dims:
            primary = weak_dims[0]
            return [
                f"如果我想优先提升“{primary}”，下一步最值得先改哪里？",
                "你能根据这次评测结果给我一个更具体的修改顺序吗？",
            ]

        if assignment_key == "python_basic":
            return [
                "如果我要把这道 Python 题写得更完整，下一步应该补哪一部分？",
                "你能帮我检查一下这道题还有哪些边界情况没覆盖吗？",
            ]

        if assignment_key == "js_func":
            return [
                "如果我要让这道 JavaScript 题拿更稳的分，最值得先补哪一项？",
                "你能帮我看看这几个函数里哪一个最需要优化吗？",
            ]

        if mode == "code":
            if any(token in source for token in ["报错", "错误", "exception", "traceback"]):
                return [
                    "你能帮我定位一下最可能出错的那一行吗？",
                    "如果我想一步步修复这个错误，应该先改哪里？",
                ]
            if any(token in source for token in ["复杂度", "效率", "优化", "性能"]):
                return [
                    "这段代码的时间复杂度大概是多少？",
                    "如果继续优化，最值得先改哪一部分？",
                ]
            if language == "python":
                return [
                    "如果按你的建议修改，下一版 Python 代码应该重点改哪里？",
                    "你能再帮我检查一下有没有边界情况没处理吗？",
                ]
            return [
                "如果按你的建议修改，下一版代码应该重点改哪里？",
                "你能再帮我检查一下有没有边界情况没处理吗？",
            ]

        if any(token in source for token in ["循环", "for", "while"]):
            return [
                "那我应该怎么判断什么时候用 for，什么时候用 while？",
                "你能给我出一道和循环相关的小练习吗？",
            ]
        if any(token in source for token in ["函数", "def", "function", "参数", "返回值"]):
            return [
                "你能再用一个简单例子解释这个函数概念吗？",
                "如果我自己写这个函数，最容易犯什么错？",
            ]
        if any(token in source for token in ["作业", "评测", "提交", "得分"]):
            return [
                "如果我要拿更高分，接下来最值得补哪一项？",
                "你能根据这道题再给我两个练习方向吗？",
            ]

        return [
            "你能把刚才的重点再用更简单的话说一遍吗？",
            "如果我下一步继续学这个主题，最适合先做什么？",
        ]

    def _weak_dimensions(self, recent_evaluation: Dict[str, Any]) -> List[str]:
        rubric = recent_evaluation.get("rubric") or []
        weak = []
        for item in rubric:
            score = float(item.get("score") or 0)
            max_score = float(item.get("max_score") or 0)
            if max_score and score < max_score * 0.75:
                weak.append(str(item.get("name") or "当前维度"))
        return weak

    def _llm_refine(self, context: Dict[str, Any], rule_suggestions: List[str]) -> List[str]:
        if not self._is_ollama_available():
            return []

        payload = {
            "student_message": context["student_message"][:500],
            "assistant_message": context["assistant_message"][:900],
            "mode": context["mode"],
            "assignment_title": context["assignment_title"],
            "language": context["language"],
            "recent_evaluation": context["recent_evaluation"],
            "rule_suggestions": rule_suggestions[:4],
        }
        prompt = (
            "你是教学对话助手。请基于上下文，生成 2 个学生下一步最自然、最具体、最适合点击继续追问的问题。"
            "优先参考候选问题，但可以优化措辞。问题必须简短、具体、和当前上下文强相关。"
            "不要输出解释，只输出 JSON 数组，例如：[\"问题1\", \"问题2\"]。\n"
            f"上下文: {json.dumps(payload, ensure_ascii=False)}"
        )

        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.2},
                },
                timeout=30,
            )
            if response.status_code != 200:
                return []
            raw_text = response.json().get("response", "")
            suggestions = self._extract_json_array(raw_text)
            return [item for item in suggestions if isinstance(item, str) and item.strip()]
        except Exception:
            return []

    def _extract_json_array(self, raw_text: str) -> List[str]:
        if not raw_text.strip():
            return []
        try:
            parsed = json.loads(raw_text)
            return parsed if isinstance(parsed, list) else []
        except Exception:
            pass

        match = re.search(r"\[.*\]", raw_text, re.S)
        if not match:
            return []

        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []

    def _is_ollama_available(self) -> bool:
        if self._ollama_checked:
            return self._ollama_available

        self._ollama_checked = True
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            self._ollama_available = response.status_code == 200
        except Exception:
            self._ollama_available = False
        return self._ollama_available

    def _dedupe_suggestions(self, suggestions: List[str]) -> List[str]:
        results: List[str] = []
        seen = set()
        for item in suggestions:
            clean = re.sub(r"\s+", " ", (item or "").strip())
            if not clean:
                continue
            key = clean.lower()
            if key in seen:
                continue
            seen.add(key)
            results.append(clean)
        return results
