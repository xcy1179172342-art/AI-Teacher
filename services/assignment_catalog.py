from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional


ASSIGNMENT_SPECS: Dict[str, Dict[str, Any]] = {
    "Python基础练习": {
        "key": "python_basic",
        "title": "Python基础练习",
        "description": "基础语法与循环练习",
        "due_date": "2026-04-20",
        "language": "python",
        "detail_sections": [
            {
                "title": "作业描述",
                "type": "paragraph",
                "content": "编写一个 Python 程序，实现 1 到 n 求和、素数判断，并为猜数字游戏搭建基础交互结构。",
            },
            {
                "title": "学习目标",
                "type": "list",
                "items": [
                    "掌握 Python 基本语法",
                    "理解函数的定义与调用",
                    "学习循环和条件语句的使用",
                ],
            },
            {
                "title": "提交要求",
                "type": "paragraph",
                "content": "在代码编辑区输入 Python 代码后提交，系统将基于函数测试用例和教师评测标准生成结果。",
            },
        ],
        "evaluation_mode": "python_function",
        "expected_functions": {
            "sum_to_n": {
                "aliases": ["sum_to_n", "calc_sum", "sum_numbers"],
                "cases": [
                    {"args": [5], "expected": 15},
                    {"args": [10], "expected": 55},
                ],
            },
            "is_prime": {
                "aliases": ["is_prime", "check_prime", "prime"],
                "cases": [
                    {"args": [2], "expected": True},
                    {"args": [9], "expected": False},
                    {"args": [17], "expected": True},
                ],
            },
        },
        "keyword_checks": [
            {"name": "猜数字游戏结构", "keywords": ["input", "random"], "score": 20},
        ],
    },
    "JavaScript函数练习": {
        "key": "js_func",
        "title": "JavaScript函数练习",
        "description": "函数与闭包基础练习",
        "due_date": "2026-04-22",
        "language": "javascript",
        "detail_sections": [
            {
                "title": "作业描述",
                "type": "paragraph",
                "content": "编写 JavaScript 函数，实现数组平均值计算、回文判断以及防抖函数。",
            },
            {
                "title": "学习目标",
                "type": "list",
                "items": [
                    "掌握 JavaScript 函数的定义与使用",
                    "理解闭包和作用域",
                    "学习函数式编程的基础概念",
                ],
            },
            {
                "title": "提交要求",
                "type": "paragraph",
                "content": "在代码编辑区输入 JavaScript 代码后提交，系统会结合教师设定的评判维度和能力点进行评测。",
            },
        ],
        "evaluation_mode": "keyword_suite",
        "keyword_groups": [
            {
                "name": "平均值函数",
                "keywords": ["function", "return", "reduce"],
                "score": 35,
            },
            {
                "name": "回文字符串判断",
                "keywords": ["split", "reverse", "join"],
                "score": 35,
            },
            {
                "name": "防抖函数",
                "keywords": ["settimeout", "cleartimeout"],
                "score": 30,
            },
        ],
    },
    "算法基础训练": {
        "key": "algo_basic",
        "title": "算法基础训练",
        "description": "排序与查找基础练习",
        "due_date": "2026-04-25",
        "language": "general",
        "detail_sections": [
            {
                "title": "作业描述",
                "type": "paragraph",
                "content": "完成二分查找、冒泡排序与斐波那契相关实现，训练基础算法思维。",
            },
            {
                "title": "学习目标",
                "type": "list",
                "items": [
                    "理解基础算法思想",
                    "掌握算法的时间复杂度分析",
                    "学习不同算法的适用场景",
                ],
            },
            {
                "title": "提交要求",
                "type": "paragraph",
                "content": "在代码编辑区提交你的算法实现，系统将基于能力点覆盖情况和教师评判标准给出评测。",
            },
        ],
        "evaluation_mode": "keyword_suite",
        "keyword_groups": [
            {
                "name": "二分查找",
                "keywords": ["left", "right", "mid"],
                "score": 35,
            },
            {
                "name": "冒泡排序",
                "keywords": ["for", "swap"],
                "score": 35,
            },
            {
                "name": "斐波那契",
                "keywords": ["fib", "recursive", "iter"],
                "score": 30,
            },
        ],
    },
}


DEFAULT_EVALUATION_CONFIGS: Dict[str, Dict[str, Any]] = {
    "python_basic": {
        "assignment_key": "python_basic",
        "title": "Python基础练习",
        "grading_standard": "允许等价实现。先看函数正确性，再看结构完整度与代码表达。",
        "grading_basis": [
            "必须优先依据函数测试与客观证据评分",
            "参考答案仅作为思路示例，不要求学生完全一致",
            "若没有代码证据，不得随意扣分",
        ],
        "reference_answer": (
            "def sum_to_n(n):\n"
            "    return n * (n + 1) // 2\n\n"
            "def is_prime(n):\n"
            "    if n < 2:\n"
            "        return False\n"
            "    for i in range(2, int(n ** 0.5) + 1):\n"
            "        if n % i == 0:\n"
            "            return False\n"
            "    return True\n\n"
            "import random\n"
            "target = random.randint(1, 100)\n"
            "guess = int(input('请输入数字: '))\n"
            "print('继续完善游戏逻辑')\n"
        ),
        "pass_threshold": 60,
        "llm_review_enabled": True,
        "llm_review_weight": 0.35,
        "dimensions": [
            {
                "key": "function_correctness",
                "name": "函数正确性",
                "max_score": 50,
                "criteria": [
                    "sum_to_n 和 is_prime 两个函数都应可执行",
                    "关键测试用例通过率应作为主要评分依据",
                ],
                "objective_mode": "mapped_checks_ratio",
                "mapped_checks": ["sum_to_n 测试用例", "is_prime 测试用例"],
                "evidence_required": True,
            },
            {
                "key": "solution_completeness",
                "name": "结构完整性",
                "max_score": 30,
                "criteria": [
                    "除了核心函数外，还应体现猜数字游戏的基础结构",
                    "代码应包含必要的输入与随机数逻辑",
                ],
                "signals": {"keywords_all": ["input", "random"]},
                "evidence_required": True,
            },
            {
                "key": "code_quality",
                "name": "代码表达",
                "max_score": 20,
                "criteria": [
                    "命名清晰，逻辑分层合理",
                    "避免明显的危险写法或无意义堆砌",
                ],
                "heuristic": "code_quality",
                "evidence_required": True,
            },
        ],
    },
    "js_func": {
        "assignment_key": "js_func",
        "title": "JavaScript函数练习",
        "grading_standard": "允许等价实现。模型必须基于教师维度、参考答案和客观证据评分，不得要求学生代码与参考答案完全一致。",
        "grading_basis": [
            "优先依据能力点覆盖和代码证据评分",
            "对于不同但合理的实现方式，需要视为有效解法",
            "若无法定位证据，则该维度最多给一半分数",
        ],
        "reference_answer": (
            "function average(arr) {\n"
            "  if (!arr || arr.length === 0) return 0;\n"
            "  return arr.reduce((sum, num) => sum + num, 0) / arr.length;\n"
            "}\n\n"
            "function isPalindrome(str) {\n"
            "  const normalized = String(str).toLowerCase();\n"
            "  return normalized === normalized.split('').reverse().join('');\n"
            "}\n\n"
            "function debounce(fn, delay) {\n"
            "  let timer = null;\n"
            "  return function (...args) {\n"
            "    clearTimeout(timer);\n"
            "    timer = setTimeout(() => fn.apply(this, args), delay);\n"
            "  };\n"
            "}\n"
        ),
        "pass_threshold": 60,
        "llm_review_enabled": True,
        "llm_review_weight": 0.4,
        "dimensions": [
            {
                "key": "functional_coverage",
                "name": "功能覆盖",
                "max_score": 40,
                "criteria": [
                    "应体现平均值、回文判断、防抖三个核心能力点",
                    "客观能力点覆盖结果是主要评分依据",
                ],
                "objective_mode": "mapped_checks_ratio",
                "mapped_checks": ["平均值函数", "回文字符串判断", "防抖函数"],
                "evidence_required": True,
            },
            {
                "key": "implementation_quality",
                "name": "实现合理性",
                "max_score": 25,
                "criteria": [
                    "实现应符合题意，允许使用不同语法风格",
                    "不要求与参考答案一致，但应能从代码中看到核心实现思路",
                ],
                "signals": {
                    "keywords_any": ["reduce", "for", "while", "split", "reverse", "settimeout", "cleartimeout"],
                    "min_length": 120,
                },
                "evidence_required": True,
            },
            {
                "key": "edge_case_handling",
                "name": "边界情况处理",
                "max_score": 20,
                "criteria": [
                    "建议处理空数组、空字符串或空函数引用等边界情况",
                    "若未体现边界意识，不得给满分",
                ],
                "signals": {
                    "keywords_any": ["length === 0", "!arr", "typeof", "string(", "null", "undefined"],
                },
                "heuristic": "edge_case_awareness",
                "evidence_required": True,
            },
            {
                "key": "code_clarity",
                "name": "代码表达",
                "max_score": 15,
                "criteria": [
                    "命名清晰，结构层次合理",
                    "避免明显的危险写法或无意义重复",
                ],
                "heuristic": "code_quality",
                "evidence_required": True,
            },
        ],
    },
    "algo_basic": {
        "assignment_key": "algo_basic",
        "title": "算法基础训练",
        "grading_standard": "优先看能力点覆盖，再看思路完整度与表达。允许使用不同算法写法，但需符合题意。",
        "grading_basis": [
            "能力点覆盖是最低要求",
            "如果实现缺少关键步骤，不得给高分",
            "参考答案仅用于辅助对照",
        ],
        "reference_answer": (
            "function binarySearch(arr, target) { /* left right mid */ }\n"
            "function bubbleSort(arr) { /* for + swap */ }\n"
            "function fib(n) { /* recursive or iter */ }\n"
        ),
        "pass_threshold": 60,
        "llm_review_enabled": False,
        "llm_review_weight": 0.0,
        "dimensions": [
            {
                "key": "coverage",
                "name": "算法能力点覆盖",
                "max_score": 60,
                "criteria": ["二分查找、冒泡排序、斐波那契三个能力点应尽量覆盖"],
                "objective_mode": "mapped_checks_ratio",
                "mapped_checks": ["二分查找", "冒泡排序", "斐波那契"],
                "evidence_required": True,
            },
            {
                "key": "logic_clarity",
                "name": "思路清晰度",
                "max_score": 25,
                "criteria": ["变量命名与步骤表达应清晰", "实现过程应具备可读性"],
                "heuristic": "code_quality",
                "evidence_required": True,
            },
            {
                "key": "boundary_awareness",
                "name": "边界意识",
                "max_score": 15,
                "criteria": ["应体现基础边界处理意识，例如空数组、起始条件、索引边界"],
                "signals": {"keywords_any": ["0", "length", "<=", ">=", "return"]},
                "heuristic": "edge_case_awareness",
                "evidence_required": True,
            },
        ],
    },
}


def list_assignment_specs() -> List[Dict[str, Any]]:
    return [deepcopy(item) for item in ASSIGNMENT_SPECS.values()]


def get_assignment_spec(title: str) -> Optional[Dict[str, Any]]:
    spec = ASSIGNMENT_SPECS.get((title or "").strip())
    return deepcopy(spec) if spec else None


def get_assignment_spec_by_key(assignment_key: str) -> Optional[Dict[str, Any]]:
    for spec in ASSIGNMENT_SPECS.values():
        if spec["key"] == (assignment_key or "").strip():
            return deepcopy(spec)
    return None


def get_default_evaluation_config(assignment_key: str) -> Optional[Dict[str, Any]]:
    config = DEFAULT_EVALUATION_CONFIGS.get((assignment_key or "").strip())
    return deepcopy(config) if config else None
