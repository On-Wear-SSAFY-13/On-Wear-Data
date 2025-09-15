import pymongo
from recommend.recommend_service import build_and_save_vectors, check_vectors_exist
from utils.mongo import connect_collection


def rebuild_vectors():
    """벡터 재생성 - 상품 데이터가 업데이트된 경우 사용"""
    result = build_and_save_vectors()
    return result


def get_vector_status():
    """벡터 상태 조회"""
    vector_collection = connect_collection("product_vectors")
    metadata = vector_collection.find_one(
        {"type": "metadata"}
    )  # 타입이 "metadata"인 문서 조회
    vector_count = vector_collection.count_documents({"type": "vector"})

    if metadata:
        return {
            "exists": True,
            "product_count": metadata.get("product_count", 0),
            "vector_dimension": metadata.get("vector_dimension", 0),
            "created_at": metadata.get("created_at"),
            "actual_vector_count": vector_count,
        }
    else:
        return {
            "exists": False,
            "product_count": 0,
            "vector_dimension": 0,
            "created_at": None,
            "actual_vector_count": vector_count,
        }


def clear_vectors():
    """벡터 데이터 삭제"""
    vector_collection = connect_collection("product_vectors")
    result = vector_collection.delete_many({})
    return result.deleted_count


#  mongoDB에 저장하는 함수
def save_vectors_to_mongo(item_vectors: dict):
    """
    벡터
    item_vectors (dict): 상품 ID를 키로, 최종 벡터를 값으로 하는 딕셔너리
    이거는 벡터화한 데이터임
    """
    try:
        collection = connect_collection("new_products_vector")

        # 상품 벡터를 문서(Document) 형태로 변환하여 일괄 처리
        operations = []
        for item_id, vector_data in item_vectors.items():
            # NumPy 배열을 MongoDB에 저장 가능한 파이썬 리스트로 변환
            vector_list = vector_data.tolist()

            # MongoDB 문서 형식에 맞춰 데이터 준비
            document = {
                "_id": item_id,
                "vector": vector_list,
            }
            # _id가 존재하면 업데이트, 없으면 삽입 (upsert=True)
            operations.append(
                pymongo.UpdateOne(
                    {"_id": document["_id"]}, {"$set": document}, upsert=True
                )
            )

        if operations:
            collection.bulk_write(operations, ordered=False)

    except:
        pass
