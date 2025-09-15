import numpy as np
import os
from typing import List, Optional
from pymongo import MongoClient
from pydantic import BaseModel,AwareDatetime
from bson import ObjectId

# ⭐️ DB 환경 변수명 수정: DB_NAME으로 변경
MONGO_URI = os.getenv("DB_MONGO_URI")
DB_NAME = os.getenv("DB_NAME") 
PRODUCTS_COLLECTION_NAME = "products_vectors"
USER_COLLECTION_NAME = 'user_vectors'

# 벡터 차원 상수 정의 (정수형으로 변경)
VECTOR_DIMENSION = 743

# DB에서 상품 벡터를 가져오는 함수
def get_item_vector_from_db(item_id: str):
    client = MongoClient(MONGO_URI)
    try:
        collection = client[DB_NAME][PRODUCTS_COLLECTION_NAME]
        try:
            object_id = ObjectId(item_id)
        except Exception:
            object_id = item_id

        item = collection.find_one({"_id": object_id})
        if item and 'vector' in item:
            return np.array(item['vector'])
        return None
    finally:
        client.close()

class UserAction(BaseModel):
    userId: str
    timestamp: AwareDatetime
    actionType: str
    itemId: Optional[str] = None
    searchTerm: Optional[str] = None

def create_user_profile_vector_logic(actions:List[UserAction]):
    if not actions:
        return {"user_profile_vector": np.zeros(VECTOR_DIMENSION).tolist(),
                "message": "전달된 사용자 행동 데이터가 없습니다."
                }
    
    weighted_vectors = []

    for action in actions:
        vector = None
        weight = 0
        
        # 행동 타입에 따라 벡터를 가져오고 가중치를 부여
        # itemId의 존재 여부를 명확히 체크하여 None 값으로 인한 에러 방지
        if action.actionType == 'like' and action.itemId:
            vector = get_item_vector_from_db(action.itemId)
            weight = 5
        elif action.actionType == 'goDetail' and action.itemId:
            vector = get_item_vector_from_db(action.itemId)
            weight = 2
        
        # 주석 처리된 검색 로직은 제외
        # elif action.actionType == 'search' and action.searchTerm:
        #     vector = vectorize_search_term(action.searchTerm)
        #     weight = 1
        
        if vector is not None and weight > 0:
            weighted_vectors.append(vector * weight)

    if weighted_vectors:
        user_profile_vector = np.mean(weighted_vectors, axis=0)
        try:
            client = MongoClient(MONGO_URI)
            collection = client[DB_NAME][USER_COLLECTION_NAME]
            user_id = actions[0].userId
            db_doc = {
                "_id": user_id,
                "profile_vector": user_profile_vector.tolist(),
            }
            collection.update_one({"_id": user_id}, {"$set": db_doc}, upsert=True)
            return {"user_profile_vector": user_profile_vector.tolist(), "message": "사용자 벡터가 성공적으로 저장되었습니다."}
        except Exception as e:
            return {"error": "DB 저장 중 오류 발생", "details": str(e)}
        finally:
            client.close()
    else:
        return {
            "user_profile_vector": np.zeros(VECTOR_DIMENSION).tolist(),
            "message": "찜 목록이 없어 0벡터를 반환했습니다."
        }