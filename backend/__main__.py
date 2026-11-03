"""
One-click-travel-agent - 主程序入口
"""

import uvicorn

from backend.config import settings


if __name__ == "__main__":
    uvicorn.run("backend.app.server:app", host=settings.HOST, port=settings.PORT)
