"""建表入口：导入模型后 create_all"""
from app.db.database import init_db
from app.models.diagnosis import DiagnosisRecord  # noqa: F401
from app.models.message import ChatMessage  # noqa: F401
from app.models.conversation import Conversation  # noqa: F401

if __name__ == "__main__":
    init_db()
    print("数据库表已创建")