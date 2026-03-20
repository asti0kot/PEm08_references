"""
Скрипт запуска приложения Мониторинг конкурентов
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn
import logging
from backend.config import settings, logger

# Настраиваем уровень логирования
logging.getLogger("competitor_monitor").setLevel(logging.INFO)

if __name__ == "__main__":
    print()
    print("=" * 60)
    print("MONITORING KONKURENTOV - AI Assistant")
    print("=" * 60)
    print()
    print(f"Web-interface:  http://localhost:{settings.api_port}")
    print(f"Documentation: http://localhost:{settings.api_port}/docs")
    print(f"ReDoc:          http://localhost:{settings.api_port}/redoc")
    print()
    print(f"Text model:     {settings.openai_model}")
    print(f"Vision model:   {settings.openai_vision_model}")
    print(f"API key:        {'Configured' if settings.openai_api_key else 'NOT SET!'}")
    print()
    print("-" * 60)
    print("Логи запросов будут отображаться ниже...")
    print("-" * 60)
    print()
    
    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level="info"
    )
