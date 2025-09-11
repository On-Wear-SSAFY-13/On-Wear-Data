import os 
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

load_dotenv()
MONGO_URI = os.getenv("DB_MONGO_URI")
DB_NAME = "S13P22E202"

# 클라이언트를 반환하고 연결을 관리하는 함수
def get_db():
    client = None
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        client.admin.command('ping') # 연결 확인
        
        db = client[DB_NAME]
        print("✅ MongoDB 연결 성공")
        yield db # FastAPI 의존성 주입에 사용
        
    except ConnectionFailure:
        print("❌ MongoDB 연결 실패")
        raise
    finally:
        if client:
            client.close()
            print("✅ MongoDB 연결 종료")

# DB 세션을 직접 얻는 함수
def get_mongo_client():
    return MongoClient(MONGO_URI)