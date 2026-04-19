# 代码分析模块

import re
from typing import Dict, List, Any, Optional

class CodeAnalyzer:
    """代码分析器"""
    
    def __init__(self):
        """初始化代码分析器"""
        self.language_patterns = {
            'python': {
                'function': r'^\s*def\s+\w+\s*\(',
                'class': r'^\s*class\s+\w+',
                'comment': r'^\s*#',
                'string': r'"""|\'\'\'|"|\'',
                'import': r'^\s*import\s+|^\s*from\s+.*\s+import'
            },
            'javascript': {
                'function': r'^\s*function\s+\w+\s*\(|^\s*const\s+\w+\s*=\s*\(.*\)\s*=>',
                'class': r'^\s*class\s+\w+',
                'comment': r'^\s*//|/\*|\*/',
                'string': r'"""|\'\'\'|"|\'',
                'import': r'^\s*import\s+|^\s*const\s+.*\s*=\s*require\('  
            },
            'java': {
                'function': r'^\s*\w+\s+\w+\s*\(.*\)\s*\{',
                'class': r'^\s*class\s+\w+',
                'comment': r'^\s*//|/\*|\*/',
                'string': r'"|\'',
                'import': r'^\s*import\s+'
            },
            'cpp': {
                'function': r'^\s*\w+\s+\w+\s*\(.*\)\s*\{',
                'class': r'^\s*class\s+\w+',
                'comment': r'^\s*//|/\*|\*/',
                'string': r'"|\'',
                'import': r'^\s*#include\s+'
            }
        }
    
    def detect_language(self, code: str) -> str:
        """检测代码语言
        
        Args:
            code: 代码内容
            
        Returns:
            检测到的语言
        """
        # 简单的语言检测逻辑
        if 'def ' in code and 'import ' in code:
            return 'python'
        elif 'function ' in code or 'const ' in code:
            return 'javascript'
        elif 'class ' in code and 'import ' in code:
            return 'java'
        elif '#include' in code and 'class ' in code:
            return 'cpp'
        else:
            return 'unknown'
    
    def analyze_code(self, code: str) -> Dict[str, Any]:
        """分析代码
        
        Args:
            code: 代码内容
            
        Returns:
            分析结果
        """
        language = self.detect_language(code)
        
        analysis = {
            'language': language,
            'metrics': self._calculate_metrics(code, language),
            'issues': self._identify_issues(code, language),
            'highlights': self._identify_highlights(code, language),
            'complexity': self._calculate_complexity(code, language)
        }
        
        return analysis
    
    def _calculate_metrics(self, code: str, language: str) -> Dict[str, Any]:
        """计算代码 metrics
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            代码 metrics
        """
        lines = code.split('\n')
        total_lines = len(lines)
        
        # 计算空行数
        blank_lines = sum(1 for line in lines if line.strip() == '')
        
        # 计算注释行数
        comment_lines = 0
        if language in self.language_patterns:
            comment_pattern = self.language_patterns[language]['comment']
            for line in lines:
                if re.search(comment_pattern, line):
                    comment_lines += 1
        
        # 计算代码行数
        code_lines = total_lines - blank_lines - comment_lines
        
        # 计算函数数量
        function_count = 0
        if language in self.language_patterns:
            function_pattern = self.language_patterns[language]['function']
            for line in lines:
                if re.search(function_pattern, line):
                    function_count += 1
        
        # 计算类数量
        class_count = 0
        if language in self.language_patterns:
            class_pattern = self.language_patterns[language]['class']
            for line in lines:
                if re.search(class_pattern, line):
                    class_count += 1
        
        return {
            'total_lines': total_lines,
            'blank_lines': blank_lines,
            'comment_lines': comment_lines,
            'code_lines': code_lines,
            'function_count': function_count,
            'class_count': class_count,
            'comment_ratio': comment_lines / total_lines if total_lines > 0 else 0
        }
    
    def _identify_issues(self, code: str, language: str) -> List[str]:
        """识别代码问题
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            问题列表
        """
        issues = []
        
        # 检查语法问题
        syntax_issues = self._check_syntax(code, language)
        issues.extend(syntax_issues)
        
        # 检查性能问题
        performance_issues = self._check_performance(code, language)
        issues.extend(performance_issues)
        
        # 检查可读性问题
        readability_issues = self._check_readability(code, language)
        issues.extend(readability_issues)
        
        # 检查安全性问题
        security_issues = self._check_security(code, language)
        issues.extend(security_issues)
        
        return issues
    
    def _check_syntax(self, code: str, language: str) -> List[str]:
        """检查语法问题
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            语法问题列表
        """
        issues = []
        
        # 检查括号匹配
        if not self._check_brackets(code):
            issues.append('括号不匹配，可能存在语法错误')
        
        # 检查引号匹配
        if not self._check_quotes(code):
            issues.append('引号不匹配，可能存在语法错误')
        
        # 检查常见语法问题
        if language == 'python':
            # 检查缩进
            if self._check_indentation(code):
                issues.append('缩进不一致，可能存在语法错误')
            
            # 检查冒号
            lines = code.split('\n')
            for i, line in enumerate(lines):
                stripped = line.strip()
                if stripped.endswith(':') and len(lines) > i + 1:
                    next_line = lines[i + 1]
                    if next_line.strip() and not next_line.startswith(' ') and not next_line.startswith('\t'):
                        issues.append(f'第{i+1}行后缺少缩进')
        
        return issues
    
    def _check_brackets(self, code: str) -> bool:
        """检查括号匹配
        
        Args:
            code: 代码内容
            
        Returns:
            是否匹配
        """
        brackets = {'(': ')', '[': ']', '{': '}'}
        stack = []
        
        for char in code:
            if char in brackets:
                stack.append(char)
            elif char in brackets.values():
                if not stack:
                    return False
                if brackets[stack.pop()] != char:
                    return False
        
        return len(stack) == 0
    
    def _check_quotes(self, code: str) -> bool:
        """检查引号匹配
        
        Args:
            code: 代码内容
            
        Returns:
            是否匹配
        """
        quotes = ['"', "'", '"""', "'''"]
        open_quotes = []
        i = 0
        
        while i < len(code):
            for quote in quotes:
                if code[i:i+len(quote)] == quote:
                    if open_quotes and open_quotes[-1] == quote:
                        open_quotes.pop()
                    else:
                        open_quotes.append(quote)
                    i += len(quote) - 1
                    break
            i += 1
        
        return len(open_quotes) == 0
    
    def _check_indentation(self, code: str) -> bool:
        """检查Python缩进
        
        Args:
            code: 代码内容
            
        Returns:
            是否存在缩进问题
        """
        lines = code.split('\n')
        indent_levels = []
        
        for line in lines:
            if line.strip():
                indent = len(line) - len(line.lstrip())
                indent_levels.append(indent)
        
        # 检查缩进是否一致
        if indent_levels:
            base_indent = min(indent_levels)
            for indent in indent_levels:
                if indent % (base_indent or 1) != 0:
                    return True
        
        return False
    
    def _check_performance(self, code: str, language: str) -> List[str]:
        """检查性能问题
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            性能问题列表
        """
        issues = []
        
        # 检查嵌套循环
        lines = code.split('\n')
        loop_count = 0
        for line in lines:
            if re.search(r'\bfor\b|\bwhile\b', line):
                loop_count += 1
        
        if loop_count > 3:
            issues.append('嵌套循环过多，可能存在性能瓶颈')
        
        # 检查重复计算
        if code.count('=') > code.count('def') * 3:
            issues.append('可能存在重复计算，考虑使用变量缓存')
        
        # 检查大型数据结构操作
        if 'list' in code and 'append' in code and code.count('append') > 10:
            issues.append('频繁的列表操作，考虑使用更高效的数据结构')
        
        return issues
    
    def _check_readability(self, code: str, language: str) -> List[str]:
        """检查可读性问题
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            可读性问题列表
        """
        issues = []
        
        # 检查注释
        lines = code.split('\n')
        comment_count = 0
        for line in lines:
            if re.search(r'#|//|/\*|\*/', line):
                comment_count += 1
        
        if comment_count < len(lines) * 0.1:
            issues.append('代码注释不足，建议添加更多注释')
        
        # 检查变量命名
        if re.search(r'\b[a-z0-9_]{1,2}\b', code):
            issues.append('变量命名过于简短，建议使用更有意义的变量名')
        
        # 检查函数长度
        function_lines = 0
        in_function = False
        max_function_lines = 0
        
        for line in lines:
            if re.search(r'\bdef\b|\bfunction\b', line):
                in_function = True
                function_lines = 0
            elif in_function and (line.strip() == '' or line.strip().startswith('#')):
                pass
            elif in_function and (line.strip().startswith('}') or line.strip().endswith(':')):
                if function_lines > 30:
                    max_function_lines = max(max_function_lines, function_lines)
                in_function = False
            elif in_function:
                function_lines += 1
        
        if max_function_lines > 30:
            issues.append('函数过长，建议拆分为多个函数')
        
        return issues
    
    def _check_security(self, code: str, language: str) -> List[str]:
        """检查安全性问题
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            安全性问题列表
        """
        issues = []
        
        # 检查SQL注入风险
        if re.search(r'SELECT.*input|INSERT.*input|UPDATE.*input', code):
            issues.append('可能存在SQL注入风险，建议使用参数化查询')
        
        # 检查XSS风险
        if re.search(r'innerHTML|document\.write', code):
            issues.append('可能存在XSS风险，建议进行输入验证')
        
        # 检查硬编码密码
        if re.search(r'password|passwd|secret|key\s*=\s*["][^"]+["]', code):
            issues.append('可能存在硬编码密码或密钥，建议使用环境变量或配置文件')
        
        return issues
    
    def _identify_highlights(self, code: str, language: str) -> List[str]:
        """识别代码亮点
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            亮点列表
        """
        highlights = []
        
        # 检查异常处理
        if 'try' in code and 'except' in code:
            highlights.append('使用了异常处理，提高了代码的健壮性')
        
        # 检查函数封装
        if re.search(r'\bdef\b|\bfunction\b', code):
            highlights.append('使用了函数封装，提高了代码的模块化程度')
        
        # 检查注释
        if re.search(r'#|//|/\*', code):
            highlights.append('添加了注释，提高了代码的可读性')
        
        # 检查代码组织
        if 'class' in code:
            highlights.append('使用了面向对象编程，提高了代码的可维护性')
        
        # 检查命名规范
        if re.search(r'\b[A-Z][a-z]+(?:[A-Z][a-z]+)*\b|\b[a-z]+(_[a-z]+)*\b', code):
            highlights.append('使用了规范的命名方式，提高了代码的可读性')
        
        return highlights
    
    def _calculate_complexity(self, code: str, language: str) -> Dict[str, Any]:
        """计算代码复杂度
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            复杂度分析
        """
        # 计算圈复杂度
        cyclomatic_complexity = 1
        lines = code.split('\n')
        
        for line in lines:
            if re.search(r'\bif\b|\belif\b|\belse\b|\bfor\b|\bwhile\b|\band\b|\bor\b|\bcase\b|\bdefault\b', line):
                cyclomatic_complexity += 1
        
        # 计算认知复杂度
        cognitive_complexity = 1
        nesting_level = 0
        
        for line in lines:
            if re.search(r'\bif\b|\bfor\b|\bwhile\b', line):
                nesting_level += 1
                cognitive_complexity += nesting_level
            elif re.search(r'\belif\b|\belse\b', line):
                cognitive_complexity += nesting_level
            elif line.strip() == '}' or line.strip().endswith(':'):
                nesting_level = max(0, nesting_level - 1)
        
        return {
            'cyclomatic_complexity': cyclomatic_complexity,
            'cognitive_complexity': cognitive_complexity,
            'complexity_level': self._get_complexity_level(cyclomatic_complexity)
        }
    
    def _get_complexity_level(self, complexity: int) -> str:
        """获取复杂度级别
        
        Args:
            complexity: 圈复杂度
            
        Returns:
            复杂度级别
        """
        if complexity <= 5:
            return '低'
        elif complexity <= 10:
            return '中'
        else:
            return '高'
    
    def generate_analysis_report(self, code: str) -> str:
        """生成分析报告
        
        Args:
            code: 代码内容
            
        Returns:
            分析报告
        """
        analysis = self.analyze_code(code)
        
        report = []
        report.append(f"# 代码分析报告")
        report.append(f"\n## 基本信息")
        report.append(f"- 编程语言: {analysis['language']}")
        report.append(f"- 总行数: {analysis['metrics']['total_lines']}")
        report.append(f"- 代码行数: {analysis['metrics']['code_lines']}")
        report.append(f"- 注释行数: {analysis['metrics']['comment_lines']}")
        report.append(f"- 函数数量: {analysis['metrics']['function_count']}")
        report.append(f"- 类数量: {analysis['metrics']['class_count']}")
        report.append(f"- 注释比例: {analysis['metrics']['comment_ratio']:.2f}")
        
        report.append(f"\n## 复杂度分析")
        report.append(f"- 圈复杂度: {analysis['complexity']['cyclomatic_complexity']} ({analysis['complexity']['complexity_level']})")
        report.append(f"- 认知复杂度: {analysis['complexity']['cognitive_complexity']}")
        
        if analysis['highlights']:
            report.append(f"\n## 代码亮点")
            for highlight in analysis['highlights']:
                report.append(f"- {highlight}")
        
        if analysis['issues']:
            report.append(f"\n## 改进建议")
            for issue in analysis['issues']:
                report.append(f"- {issue}")
        
        report.append(f"\n## 总结")
        if not analysis['issues']:
            report.append("代码质量良好，未发现明显问题。")
        else:
            report.append(f"发现 {len(analysis['issues'])} 个需要改进的问题。")
        
        return '\n'.join(report)
