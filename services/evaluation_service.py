from __future__ import annotations

import ast
import json
import math
import random
import re
from typing import Any, Dict, List, Optional

import requests

from storage.data_store import DataStore

from .assignment_catalog import (
    get_assignment_spec,
    get_assignment_spec_by_key,
    get_default_evaluation_config,
)


class EvaluationService:
    """Hybrid evaluator: objective checks + teacher rubric + optional LLM review."""

    def __init__(
        self,
        store: Optional[DataStore] = None,
        *,
        ollama_url: str = "http://localhost:11434/api/generate",
        ollama_model: str = "deepseek-r1:14b",
    ):
        self.store = store
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        self._ollama_checked = False
        self._ollama_available = False

    def evaluate_submission(
        self,
        *,
        title: str,
        assignment_key: str = "",
        submission_content: str = "",
    ) -> Dict[str, Any]:
        clean_title = (title or "").strip()
        clean_content = (submission_content or "").strip()
        spec = (
            get_assignment_spec_by_key(assignment_key)
            if assignment_key
            else get_assignment_spec(clean_title)
        )

        if not spec:
            return self._fallback_rule_evaluation(clean_title, clean_content)

        config = self._load_evaluation_config(spec)
        objective_result = self._evaluate_objective(spec, clean_content)
        final_result = self._evaluate_teacher_rubric(
            spec=spec,
            config=config,
            submission_content=clean_content,
            objective_result=objective_result,
        )
        final_result["evaluation_result"]["assignment_key"] = spec["key"]
        return final_result

    def _load_evaluation_config(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        if self.store:
            saved = self.store.get_assignment_evaluation_config(spec["key"])
            if saved and saved.get("config"):
                return saved["config"]
        return get_default_evaluation_config(spec["key"]) or {
            "assignment_key": spec["key"],
            "title": spec["title"],
            "pass_threshold": 60,
            "dimensions": [],
            "llm_review_enabled": False,
            "llm_review_weight": 0.0,
        }

    def _evaluate_objective(self, spec: Dict[str, Any], submission_content: str) -> Dict[str, Any]:
        mode = spec.get("evaluation_mode")
        if mode == "python_function":
            return self._evaluate_python_functions(spec, submission_content)
        if mode == "keyword_suite":
            return self._evaluate_keyword_suite(spec, submission_content)
        return self._fallback_rule_evaluation(spec["title"], submission_content)

    def _evaluate_python_functions(self, spec: Dict[str, Any], submission_content: str) -> Dict[str, Any]:
        if not submission_content.strip():
            return self._empty_submission_result(spec["title"], "python_function")

        try:
            namespace = self._load_python_functions(submission_content)
        except Exception as exc:
            return {
                "score": 10,
                "max_score": 100,
                "passed": False,
                "summary": "代码未通过语法解析",
                "feedback": f"系统在解析你的 Python 提交时遇到了问题：{exc}。建议先修复语法错误后再提交。",
                "rubric": [
                    {
                        "name": "语法解析",
                        "score": 10,
                        "max_score": 40,
                        "passed": False,
                        "comment": f"解析失败：{exc}",
                    }
                ],
                "evaluation_result": {
                    "evaluation_type": "python_function_suite",
                    "checks_run": ["syntax_parse"],
                    "content_provided": True,
                },
            }

        rubric: List[Dict[str, Any]] = []
        checks_run: List[str] = []

        for function_name, config in spec["expected_functions"].items():
            score, comment, passed = self._run_function_cases(namespace, function_name, config)
            rubric.append(
                {
                    "name": f"{function_name} 测试用例",
                    "score": score,
                    "max_score": 40,
                    "passed": passed,
                    "comment": comment,
                }
            )
            checks_run.append(function_name)

        keyword_bonus = self._run_keyword_bonus(spec.get("keyword_checks", []), submission_content)
        rubric.extend(keyword_bonus["rubric"])
        checks_run.extend(keyword_bonus["checks_run"])

        return self._finalize_objective_result(
            rubric,
            evaluation_type="python_function_suite",
            checks_run=checks_run,
            content_provided=True,
        )

    def _evaluate_keyword_suite(self, spec: Dict[str, Any], submission_content: str) -> Dict[str, Any]:
        if not submission_content.strip():
            return self._empty_submission_result(spec["title"], "keyword_suite")

        rubric: List[Dict[str, Any]] = []
        checks_run: List[str] = []
        content_lower = submission_content.lower()

        for group in spec.get("keyword_groups", []):
            keywords = [keyword.lower() for keyword in group["keywords"]]
            matched = [keyword for keyword in keywords if keyword in content_lower]
            passed = len(matched) == len(keywords)
            partial_ratio = len(matched) / len(keywords) if keywords else 0
            score = round(group["score"] * partial_ratio, 2)
            rubric.append(
                {
                    "name": group["name"],
                    "score": score,
                    "max_score": group["score"],
                    "passed": passed,
                    "comment": (
                        f"命中关键词: {', '.join(matched)}"
                        if matched
                        else "暂未命中该能力点对应的关键实现。"
                    ),
                }
            )
            checks_run.append(group["name"])

        return self._finalize_objective_result(
            rubric,
            evaluation_type="keyword_suite",
            checks_run=checks_run,
            content_provided=True,
        )

    def _evaluate_teacher_rubric(
        self,
        *,
        spec: Dict[str, Any],
        config: Dict[str, Any],
        submission_content: str,
        objective_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        dimensions = config.get("dimensions") or []
        if not dimensions:
            return objective_result

        llm_scores = self._score_dimensions_with_llm(
            spec=spec,
            config=config,
            submission_content=submission_content,
            objective_result=objective_result,
        )
        llm_weight = float(config.get("llm_review_weight", 0.0) or 0.0)
        if llm_scores:
            llm_weight = max(0.0, min(0.6, llm_weight))
        else:
            llm_weight = 0.0

        rubric: List[Dict[str, Any]] = []
        weak_dimensions: List[str] = []
        llm_used = False

        for dimension in dimensions:
            heuristic = self._score_dimension_heuristic(
                dimension=dimension,
                config=config,
                submission_content=submission_content,
                objective_result=objective_result,
            )

            final_score = heuristic["score"]
            reason_parts = [heuristic["reason"]]
            evidence = list(heuristic["evidence"])
            llm_item = llm_scores.get(dimension.get("key")) if llm_scores else None

            if llm_item:
                llm_used = True
                blended = round(
                    heuristic["score"] * (1 - llm_weight) + llm_item["score"] * llm_weight,
                    2,
                )
                final_score = max(0.0, min(float(dimension["max_score"]), blended))
                reason_parts.append(f"AI复核: {llm_item['reason']}")
                evidence.extend(llm_item.get("evidence", []))

            if dimension.get("evidence_required") and not evidence:
                final_score = min(final_score, round(float(dimension["max_score"]) * 0.5, 2))
                reason_parts.append("因缺少可定位证据，该维度已自动降权。")

            passed = final_score >= float(dimension["max_score"]) * 0.6
            if not passed:
                weak_dimensions.append(dimension["name"])

            unique_evidence = self._compact_evidence(evidence)
            comment = " ".join(part for part in reason_parts if part).strip()
            if unique_evidence:
                comment = f"{comment} 证据: {' | '.join(unique_evidence[:3])}".strip()

            rubric.append(
                {
                    "name": dimension["name"],
                    "score": round(final_score, 2),
                    "max_score": float(dimension["max_score"]),
                    "passed": passed,
                    "comment": comment,
                }
            )

        total_score = round(sum(item["score"] for item in rubric), 2)
        max_score = round(sum(item["max_score"] for item in rubric), 2)
        pass_threshold = float(config.get("pass_threshold", 60) or 60)
        passed = total_score >= pass_threshold

        if not submission_content.strip():
            summary = "作业已进入评测流程，但未检测到有效提交内容"
            feedback = "当前没有可评分的代码或答案，建议先补充提交内容后再评测。"
        elif passed:
            summary = "作业已通过当前教师评分标准"
            feedback = "本次提交已经满足当前教师设定的主要评判维度。"
            if weak_dimensions:
                feedback += f" 下一步建议继续优化这些维度: {'、'.join(weak_dimensions)}。"
        else:
            summary = "作业尚未达到当前教师评分标准"
            feedback = "建议优先修复以下薄弱维度: " + "、".join(weak_dimensions or ["核心要求未满足"]) + "。"

        return {
            "score": total_score,
            "max_score": max_score,
            "passed": passed,
            "summary": summary,
            "feedback": feedback,
            "rubric": rubric,
            "evaluation_result": {
                "evaluation_type": "teacher_rubric_hybrid",
                "objective_evaluation": objective_result,
                "teacher_config_summary": {
                    "assignment_key": config.get("assignment_key"),
                    "pass_threshold": pass_threshold,
                    "dimension_count": len(dimensions),
                },
                "guardrails": {
                    "evidence_required": True,
                    "allow_equivalent_solutions": True,
                    "llm_review_used": llm_used,
                    "llm_review_weight": llm_weight,
                },
                "llm_dimension_scores": llm_scores if llm_used else {},
            },
        }

    def _score_dimension_heuristic(
        self,
        *,
        dimension: Dict[str, Any],
        config: Dict[str, Any],
        submission_content: str,
        objective_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        max_score = float(dimension.get("max_score", 0) or 0)
        evidence: List[str] = []
        ratios: List[float] = []

        objective_mode = dimension.get("objective_mode")
        if objective_mode == "mapped_checks_ratio":
            objective_ratio, objective_evidence = self._objective_ratio_for_dimension(
                dimension=dimension,
                objective_result=objective_result,
            )
            ratios.append(objective_ratio)
            evidence.extend(objective_evidence)

        heuristic_name = dimension.get("heuristic")
        if heuristic_name == "code_quality":
            heuristic_ratio, heuristic_evidence, heuristic_reason = self._code_quality_ratio(submission_content)
            ratios.append(heuristic_ratio)
            evidence.extend(heuristic_evidence)
        elif heuristic_name == "edge_case_awareness":
            edge_ratio, edge_evidence = self._signal_ratio(dimension.get("signals", {}), submission_content)
            ratios.append(edge_ratio)
            evidence.extend(edge_evidence)
            heuristic_reason = "已根据边界处理相关证据进行评分。"
        else:
            heuristic_reason = "已根据教师设定的能力点信号进行评分。"

        signal_ratio, signal_evidence = self._signal_ratio(dimension.get("signals", {}), submission_content)
        if dimension.get("signals"):
            ratios.append(signal_ratio)
            evidence.extend(signal_evidence)

        if not ratios:
            ratios.append(self._reference_alignment_ratio(submission_content, config.get("reference_answer", "")))

        ratio = sum(ratios) / len(ratios) if ratios else 0.0
        score = round(max_score * max(0.0, min(1.0, ratio)), 2)
        return {
            "score": score,
            "reason": heuristic_reason,
            "evidence": self._compact_evidence(evidence),
        }

    def _objective_ratio_for_dimension(
        self,
        *,
        dimension: Dict[str, Any],
        objective_result: Dict[str, Any],
    ) -> tuple[float, List[str]]:
        rubric = objective_result.get("rubric", [])
        mapped = dimension.get("mapped_checks") or []
        if not mapped:
            total = objective_result.get("max_score") or 0
            score = objective_result.get("score") or 0
            ratio = float(score) / float(total) if total else 0.0
            return ratio, [objective_result.get("summary", "已引用客观评测结果")]

        matched_rows = [item for item in rubric if item.get("name") in mapped]
        if not matched_rows:
            return 0.0, []

        ratios = []
        evidence = []
        for item in matched_rows:
            max_score = item.get("max_score") or 0
            score = item.get("score") or 0
            ratios.append(float(score) / float(max_score) if max_score else 0.0)
            evidence.append(f"{item.get('name')}: {item.get('comment', '')}")
        return sum(ratios) / len(ratios), evidence

    def _signal_ratio(self, signals: Dict[str, Any], submission_content: str) -> tuple[float, List[str]]:
        if not signals:
            return 0.0, []

        text = (submission_content or "").lower()
        ratios = []
        evidence = []

        keywords_all = [item.lower() for item in signals.get("keywords_all", [])]
        if keywords_all:
            matched = [item for item in keywords_all if item in text]
            ratios.append(len(matched) / len(keywords_all))
            if matched:
                evidence.append("命中关键词(all): " + ", ".join(matched))

        keywords_any = [item.lower() for item in signals.get("keywords_any", [])]
        if keywords_any:
            matched = [item for item in keywords_any if item in text]
            ratios.append(len(matched) / len(keywords_any))
            if matched:
                evidence.append("命中关键词(any): " + ", ".join(matched[:4]))

        min_length = signals.get("min_length")
        if isinstance(min_length, (int, float)) and min_length > 0:
            length_ratio = min(1.0, len(submission_content.strip()) / float(min_length))
            ratios.append(length_ratio)
            evidence.append(f"提交长度 {len(submission_content.strip())}/{int(min_length)}")

        if not ratios:
            return 0.0, evidence
        return sum(ratios) / len(ratios), evidence

    def _reference_alignment_ratio(self, submission_content: str, reference_answer: str) -> float:
        if not submission_content.strip() or not reference_answer.strip():
            return 0.0
        submission_tokens = set(re.findall(r"[A-Za-z_]{2,}", submission_content.lower()))
        reference_tokens = set(re.findall(r"[A-Za-z_]{2,}", reference_answer.lower()))
        if not submission_tokens or not reference_tokens:
            return 0.0
        overlap = submission_tokens & reference_tokens
        return min(0.75, len(overlap) / max(len(reference_tokens), 1))

    def _code_quality_ratio(self, submission_content: str) -> tuple[float, List[str], str]:
        text = submission_content or ""
        lowered = text.lower()
        evidence = []
        ratio = 1.0

        if len(text.strip()) < 60:
            ratio -= 0.25
        else:
            evidence.append("代码长度达到基础阅读要求")

        if any(marker in lowered for marker in ["function ", "def ", "const ", "let "]):
            evidence.append("具备函数或变量定义结构")
        else:
            ratio -= 0.2

        if any(marker in lowered for marker in ["eval(", "document.write", "exec("]):
            ratio -= 0.3
            evidence.append("检测到高风险写法")

        if any(marker in text for marker in ["//", "#"]):
            evidence.append("包含注释或说明性内容")

        ratio = max(0.0, min(1.0, ratio))
        return ratio, evidence, "已根据代码结构、可读性与风险写法进行评分。"

    def _score_dimensions_with_llm(
        self,
        *,
        spec: Dict[str, Any],
        config: Dict[str, Any],
        submission_content: str,
        objective_result: Dict[str, Any],
    ) -> Dict[str, Dict[str, Any]]:
        if not submission_content.strip():
            return {}
        if not config.get("llm_review_enabled"):
            return {}
        if not self._is_ollama_available():
            return {}

        payload = {
            "assignment_title": spec["title"],
            "grading_standard": config.get("grading_standard", ""),
            "grading_basis": config.get("grading_basis", []),
            "reference_answer": config.get("reference_answer", "")[:1800],
            "objective_summary": objective_result.get("summary", ""),
            "objective_rubric": objective_result.get("rubric", []),
            "dimensions": [
                {
                    "key": item.get("key"),
                    "name": item.get("name"),
                    "max_score": item.get("max_score"),
                    "criteria": item.get("criteria", []),
                }
                for item in config.get("dimensions", [])
            ],
            "submission": submission_content[:4000],
        }

        prompt = (
            "你是教学评测助手。必须严格按照教师评分维度评分，不得把参考答案当成唯一标准。"
            "允许等价实现。若缺少证据，请降低分数。请只输出 JSON，不要输出任何额外说明。\n"
            "JSON 格式如下："
            '{"dimensions":[{"key":"维度key","score":数字,"reason":"简短理由","evidence":["证据1","证据2"]}]}\n'
            f"评测输入: {json.dumps(payload, ensure_ascii=False)}"
        )

        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1},
                },
                timeout=45,
            )
            if response.status_code != 200:
                return {}

            raw_text = response.json().get("response", "")
            parsed = self._extract_json_object(raw_text)
            if not parsed:
                return {}

            allowed = {item["key"]: item for item in config.get("dimensions", [])}
            results: Dict[str, Dict[str, Any]] = {}
            for item in parsed.get("dimensions", []):
                key = item.get("key")
                if key not in allowed:
                    continue

                max_score = float(allowed[key].get("max_score", 0) or 0)
                try:
                    score = float(item.get("score", 0))
                except (TypeError, ValueError):
                    continue

                reason = str(item.get("reason", "")).strip()
                evidence = [str(value).strip() for value in item.get("evidence", []) if str(value).strip()]
                results[key] = {
                    "score": max(0.0, min(max_score, score)),
                    "reason": reason or "AI 已给出维度评分。",
                    "evidence": evidence,
                }
            return results
        except Exception:
            return {}

    def _extract_json_object(self, raw_text: str) -> Dict[str, Any]:
        if not raw_text.strip():
            return {}
        try:
            return json.loads(raw_text)
        except Exception:
            pass

        match = re.search(r"\{.*\}", raw_text, re.S)
        if not match:
            return {}

        try:
            return json.loads(match.group(0))
        except Exception:
            return {}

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

    def _run_function_cases(self, namespace: Dict[str, Any], function_name: str, config: Dict[str, Any]):
        candidate = None
        for alias in config.get("aliases", []):
            maybe_func = namespace.get(alias)
            if callable(maybe_func):
                candidate = maybe_func
                break

        max_score = 40
        if candidate is None:
            return 0, f"未找到可执行函数，建议至少实现 {function_name} 或其等价函数名。", False

        passed_cases = 0
        case_count = len(config.get("cases", []))
        failure_messages = []

        for case in config.get("cases", []):
            try:
                actual = candidate(*case["args"])
                if actual == case["expected"]:
                    passed_cases += 1
                else:
                    failure_messages.append(
                        f"输入 {case['args']} 期望 {case['expected']}，实际得到 {actual}"
                    )
            except Exception as exc:
                failure_messages.append(f"输入 {case['args']} 执行报错: {exc}")

        score = round(max_score * (passed_cases / case_count), 2) if case_count else max_score
        if passed_cases == case_count:
            return score, f"{function_name} 已通过全部测试用例。", True
        return score, "；".join(failure_messages[:2]), False

    def _run_keyword_bonus(self, checks: List[Dict[str, Any]], submission_content: str) -> Dict[str, Any]:
        rubric = []
        checks_run = []
        content_lower = submission_content.lower()
        for check in checks:
            keywords = [keyword.lower() for keyword in check.get("keywords", [])]
            matched = all(keyword in content_lower for keyword in keywords)
            rubric.append(
                {
                    "name": check["name"],
                    "score": check["score"] if matched else 0,
                    "max_score": check["score"],
                    "passed": matched,
                    "comment": (
                        "已检测到相关实现结构。"
                        if matched
                        else f"建议补充这些关键词对应的结构: {', '.join(check['keywords'])}"
                    ),
                }
            )
            checks_run.append(check["name"])

        return {"rubric": rubric, "checks_run": checks_run}

    def _load_python_functions(self, submission_content: str) -> Dict[str, Any]:
        tree = ast.parse(submission_content)
        allowed_nodes = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Import, ast.ImportFrom, ast.ClassDef)):
                allowed_nodes.append(node)

        safe_module = ast.Module(body=allowed_nodes, type_ignores=[])
        compiled = compile(safe_module, "<submission>", "exec")
        allowed_imports = {
            "math": math,
            "random": random,
        }

        def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name in allowed_imports:
                return allowed_imports[name]
            raise ImportError(f"module '{name}' is not allowed in evaluation sandbox")

        safe_builtins = {
            "range": range,
            "sum": sum,
            "len": len,
            "min": min,
            "max": max,
            "abs": abs,
            "all": all,
            "any": any,
            "enumerate": enumerate,
            "list": list,
            "dict": dict,
            "set": set,
            "tuple": tuple,
            "int": int,
            "float": float,
            "str": str,
            "bool": bool,
            "__import__": safe_import,
        }
        namespace: Dict[str, Any] = {"__builtins__": safe_builtins, "math": math, "random": random}
        exec(compiled, namespace, namespace)
        return namespace

    def _finalize_objective_result(
        self,
        rubric: List[Dict[str, Any]],
        *,
        evaluation_type: str,
        checks_run: List[str],
        content_provided: bool,
    ) -> Dict[str, Any]:
        score = round(sum(item["score"] for item in rubric), 2)
        max_score = round(sum(item["max_score"] for item in rubric), 2)
        passed = score >= max_score * 0.6 if max_score else False
        missing = [item["name"] for item in rubric if not item["passed"]]

        if passed and not missing:
            summary = "作业已通过当前客观测试用例评测。"
            feedback = "当前提交已通过当前版本的客观检查，下一步可以继续补充注释、边界处理和代码表达。"
        elif passed:
            summary = "作业已通过基础客观评测，但仍有提升空间。"
            feedback = "当前提交已经达到通过线，仍建议继续优化这些能力点: " + "、".join(missing) + "。"
        else:
            summary = "作业尚未通过当前客观评测。"
            feedback = "建议优先修复这些关键能力点: " + "、".join(missing or ["核心要求"]) + "。"

        return {
            "score": score,
            "max_score": max_score,
            "passed": passed,
            "summary": summary,
            "feedback": feedback,
            "rubric": rubric,
            "evaluation_result": {
                "evaluation_type": evaluation_type,
                "checks_run": checks_run,
                "content_provided": content_provided,
            },
        }

    def _empty_submission_result(self, title: str, evaluation_type: str) -> Dict[str, Any]:
        return {
            "score": 0,
            "max_score": 100,
            "passed": False,
            "summary": "作业已提交，但没有检测到有效内容。",
            "feedback": f"{title} 已进入评测流程，但当前提交为空。建议补充代码或答案后再次提交。",
            "rubric": [
                {
                    "name": "提交内容完整性",
                    "score": 0,
                    "max_score": 100,
                    "passed": False,
                    "comment": "未检测到可评测内容。",
                }
            ],
            "evaluation_result": {
                "evaluation_type": evaluation_type,
                "checks_run": ["content_presence"],
                "content_provided": False,
            },
        }

    def _fallback_rule_evaluation(self, title: str, submission_content: str = "") -> Dict[str, Any]:
        has_content = bool(submission_content)
        length_ok = len(submission_content) >= 20 if has_content else False
        title_match = bool(title)

        rubric = [
            {
                "name": "作业识别",
                "score": 20 if title_match else 0,
                "max_score": 20,
                "passed": title_match,
                "comment": "已识别到作业标题。" if title_match else "未识别到有效作业标题。",
            },
            {
                "name": "提交内容完整性",
                "score": 40 if has_content else 10,
                "max_score": 40,
                "passed": has_content,
                "comment": "已检测到作业内容。" if has_content else "当前提交未包含代码或答案内容。",
            },
            {
                "name": "基础实现充分度",
                "score": 40 if length_ok else (20 if has_content else 0),
                "max_score": 40,
                "passed": length_ok,
                "comment": (
                    "提交内容长度满足基础评测要求。"
                    if length_ok
                    else "实现内容较少，建议补充核心逻辑与说明。"
                ),
            },
        ]
        return self._finalize_objective_result(
            rubric,
            evaluation_type="rule_based_mvp",
            checks_run=[item["name"] for item in rubric],
            content_provided=bool(submission_content),
        )

    def _compact_evidence(self, evidence: List[str]) -> List[str]:
        compact: List[str] = []
        for item in evidence:
            clean = (item or "").strip()
            if clean and clean not in compact:
                compact.append(clean)
        return compact
