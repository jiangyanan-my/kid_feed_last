"""
启动脚本
"""
import uvicorn
from config import API_HOST, API_PORT

if __name__ == "__main__":
    print("育儿智能体服务启动中...")
    print(f"API地址: http://{API_HOST}:{API_PORT}")
    print("前端页面: 请用浏览器打开 static/index.html")

    uvicorn.run(
        "main:app",
        host=API_HOST,
        port=API_PORT,
        reload=False
    )
