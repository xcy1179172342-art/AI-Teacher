#!/usr/bin/env python3
from __future__ import annotations

import requests

from app_factory import create_app

app = create_app()


def check_ollama_status() -> None:
    print("=" * 50)
    print("苏格拉底式 AI 编程老师 - 本地版本")
    print("使用 Ollama 本地模型 (deepseek-r1:14b)")
    print("=" * 50)

    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            print("[OK] Ollama 服务已连接")
            models = response.json().get("models", [])
            if models:
                print(f"[OK] 可用模型: {', '.join(model['name'] for model in models)}")
        else:
            print("[WARN] Ollama 服务未响应")
    except Exception as exc:  # pragma: no cover - startup visibility only
        print(f"[WARN] 无法连接 Ollama 服务: {exc}")
        print("   请确认 Ollama 已启动: ollama serve")


if __name__ == "__main__":
    check_ollama_status()
    app.run(debug=False, port=5003, use_reloader=False)
