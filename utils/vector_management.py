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
        {"type": "metadata"})  # 타입이 "metadata"인 문서 조회
    vector_count = vector_collection.count_documents({"type": "vector"})

    if metadata:
        return {
            "exists": True,
            "product_count": metadata.get("product_count", 0),
            "vector_dimension": metadata.get("vector_dimension", 0),
            "created_at": metadata.get("created_at"),
            "actual_vector_count": vector_count
        }
    else:
        return {
            "exists": False,
            "product_count": 0,
            "vector_dimension": 0,
            "created_at": None,
            "actual_vector_count": vector_count
        }


def clear_vectors():
    """벡터 데이터 삭제"""
    vector_collection = connect_collection("product_vectors")
    result = vector_collection.delete_many({})
    return result.deleted_count
