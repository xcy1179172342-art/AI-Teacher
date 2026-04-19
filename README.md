# 苏格拉底式AI编程老师

## 项目概述

苏格拉底式AI编程老师是一个基于大语言模型的智能教学系统，采用苏格拉底式教学方法，通过引导式提问帮助学生发现代码问题，培养独立思考能力。

### 核心功能

- **苏格拉底式教学**：通过引导式提问帮助学生发现代码问题
- **代码分析**：检查代码的正确性、效率、可读性和安全性
- **互动对话**：与学生进行自然流畅的交流
- **作业管理**：布置和检查作业，形成教学闭环
- **学习进度跟踪**：记录学生的学习情况和进步
- **文件管理**：支持代码文件的上传、下载和修改

## 技术架构

### 系统组件

1. **核心Agent**：基于大语言模型，实现苏格拉底式教学逻辑
2. **代码分析模块**：负责代码检查和问题识别
3. **对话管理模块**：处理多轮对话和上下文管理
4. **文件管理模块**：处理代码文件的上传、下载和修改
5. **数据存储模块**：存储学生信息、作业和学习进度

### 技术栈

- **后端**：Python 3.8+
- **前端**：HTML5 + CSS3 + JavaScript
- **数据库**：SQLite
- **大语言模型**：Claude 3.5 / GPT-4

## 目录结构

```
ai_teacher/
├── core/              # 核心模块
│   └── socratic_agent.py    # 苏格拉底式Agent
├── analysis/          # 代码分析模块
│   └── code_analyzer.py      # 代码分析器
├── dialogue/          # 对话管理模块
│   └── dialogue_manager.py   # 对话管理器
├── file_management/   # 文件管理模块
│   └── file_manager.py       # 文件管理器
├── storage/           # 数据存储模块
│   └── data_store.py          # 数据存储管理
├── config/            # 配置模块
│   └── agent_config.py        # Agent配置
├── frontend/          # 前端界面
│   └── public/               # 静态文件
├── docs/              # 文档
└── test_core功能.py    # 测试脚本
```

## 快速开始

### 环境要求

- Python 3.8 或更高版本
- pip 包管理器

### 安装和运行

1. **克隆项目**

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **运行前端服务器**
   ```bash
   cd frontend/public
   python -m http.server 8080
   ```

4. **访问界面**
   打开浏览器，访问 `http://localhost:8080`

## 使用指南

### 学生界面

1. **仪表盘**：查看学习进度和待完成作业
2. **对话窗口**：与AI老师进行交流
3. **代码编辑器**：编写和提交代码
4. **作业管理**：查看和提交作业
5. **学习资源**：访问教学资料

### 开发者界面

1. **Agent配置**：修改核心提示词和参数
2. **代码分析设置**：调整分析规则和阈值
3. **教学内容管理**：管理课程内容和作业模板
4. **系统监控**：查看系统性能和使用统计
5. **用户管理**：管理学生账户和权限

## API 文档

### 核心Agent API

```python
from ai_teacher.core.socratic_agent import SocraticAgent

# 初始化Agent
game = SocraticAgent()

# 处理消息
response = game.process_message("你好")

# 处理代码
code_response = game.process_message("def hello():\n    print('Hello')", is_code=True)
```

### 代码分析API

```python
from ai_teacher.analysis.code_analyzer import CodeAnalyzer

# 初始化分析器
analyzer = CodeAnalyzer()

# 分析代码
analysis = analyzer.analyze_code("def hello():\n    print('Hello')")

# 生成分析报告
report = analyzer.generate_analysis_report("def hello():\n    print('Hello')")
```

### 对话管理API

```python
from ai_teacher.dialogue.dialogue_manager import DialogueManager

# 初始化对话管理器
manager = DialogueManager()

# 创建会话
session = manager.create_session("session_id")

# 添加消息
message = manager.add_message("session_id", "student", "你好")

# 获取历史记录
history = manager.get_history("session_id")
```

### 文件管理API

```python
from ai_teacher.file_management.file_manager import FileManager

# 初始化文件管理器
manager = FileManager()

# 上传文件
file_info = manager.upload_file("def hello():\n    print('Hello')", "test.py", "session_id")

# 下载文件
content = manager.download_file(file_info['file_id'], "session_id")
```

### 数据存储API

```python
from ai_teacher.storage.data_store import DataStore

# 初始化数据存储
store = DataStore()

# 添加学生
store.add_student("student_id", "姓名", "email@example.com", "beginner", "python")

# 添加作业
store.add_assignment("assignment_id", "student_id", "标题", "描述", "2026-05-01")

# 更新学习进度
store.update_learning_progress("student_id", "Python基础", 65)
```

## 部署指南

### 本地部署

1. 克隆项目到本地
2. 安装依赖
3. 运行前端服务器
4. 访问 `http://localhost:8080`

### 云服务部署

1. 准备云服务器
2. 安装Python环境
3. 部署项目
4. 配置Nginx或Apache作为反向代理
5. 访问服务器IP地址

## 配置说明

### Agent配置

在 `config/agent_config.py` 中可以修改以下配置：

- `AGENT_NAME`：Agent名称
- `MAX_TOKENS`：最大Token数
- `TEMPERATURE`：温度参数
- `TEACHING_METHOD`：教学方法
- `MAX_QUESTIONS_PER_SESSION`：每会话最大问题数

### 代码分析配置

在 `analysis/code_analyzer.py` 中可以修改以下配置：

- `language_patterns`：语言模式
- `max_file_size`：最大文件大小
- `allowed_extensions`：允许的文件扩展名

## 开发指南

### 扩展功能

1. **添加新的语言支持**：在 `code_analyzer.py` 中添加新的语言模式
2. **扩展代码分析规则**：在 `code_analyzer.py` 中添加新的分析规则
3. **添加新的教学方法**：在 `socratic_agent.py` 中实现新的教学逻辑
4. **扩展前端功能**：在 `frontend/public` 中修改前端界面

### 测试

运行测试脚本：

```bash
python test_core功能.py
```

## 故障排除

### 常见问题

1. **Unicode编码错误**：在Windows命令行中可能会出现编码错误，需要设置环境变量 `PYTHONIOENCODING=utf-8`

2. **文件上传失败**：检查文件大小是否超过限制，文件类型是否被允许

3. **数据库连接失败**：检查SQLite数据库文件权限

4. **前端无法访问**：检查端口是否被占用，防火墙是否允许访问

## 贡献指南

1. Fork项目
2. 创建特性分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 许可证

本项目采用 MIT 许可证。

## 联系我们

如果您有任何问题或建议，请通过以下方式联系我们：

- 邮箱：contact@example.com
- GitHub：https://github.com/username/ai-teacher

---

*苏格拉底式AI编程老师 v1.0 | 用心培养每一位程序员*
