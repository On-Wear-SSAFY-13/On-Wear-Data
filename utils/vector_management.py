from datetime import datetime
import numpy as np
from utils.mongo import connect_collection

from sklearn.feature_extraction.text import TfidfVectorizer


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


def build_and_save_vectors():

    collection = connect_collection("products")
    vector_collection = connect_collection("product_vectors")

    # 기존 벡터 데이터 삭제
    vector_collection.delete_many({})

    products = list(
        collection.find(
            {},
            {
                "id": 1,
                "brand": 1,
                "subCategory": 1,
                "majorCategory": 1,
                "styleList": 1,
                "minorCategoryList": 1,
            },
        )
    )

    product_features = []
    product_ids = []

    for product in products:
        features = []

        if "brand" in product:
            features.append(product["brand"])
        if "subCategory" in product:
            features.append(product["subCategory"])
        if "majorCategory" in product:
            features.append(product["majorCategory"])

        if "styleList" in product:
            for style in product["styleList"]:
                repeat_count = max(1, style["percentage"] // 20)
                features.extend([style["name"]] * repeat_count)

        if "minorCategoryList" in product:
            for minor in product["minorCategoryList"]:
                repeat_count = max(1, minor["percentage"] // 20)
                features.extend([minor["name"]] * repeat_count)

        product_features.append(" ".join(features))
        product_ids.append(product["id"])

    # TF-IDF 벡터화
    vectorizer = TfidfVectorizer(max_features=500, stop_words=None)
    product_vectors = vectorizer.fit_transform(product_features)

    # 벡터 데이터를 MongoDB에 저장
    vector_documents = []

    # 메타데이터 저장
    meta_doc = {
        "type": "metadata",
        # 500차원 벡터의 각 차원에 해당하는 단어 목록
        "feature_names": vectorizer.get_feature_names_out().tolist(),
        # 단어 -> 인덱스 매핑
        # np.generic 타입을 int로 변환하여 JSON 직렬화 문제 해결
        "vocab": {
            k: int(v) if isinstance(v, np.generic) else v
            for k, v in vectorizer.vocabulary_.items()
        },
        # 상품 수
        "product_count": int(len(product_ids)),
        # 벡터 차원 수
        "vector_dimension": int(product_vectors.shape[1]),
        "created_at": datetime.now(),
        # 벡터화 파라미터
        "vectorizer_params": {"max_features": 500, "stop_words": None},
    }
    vector_documents.append(meta_doc)

    # 각 상품의 벡터 저장
    for i, product_id in enumerate(product_ids):
        vector_array = product_vectors[i].toarray()[0]  # sparse to dense
        vector_doc = {
            "type": "vector",
            "product_id": product_id,
            "vector": vector_array.tolist(),  # numpy array를 리스트로 변환
            "vector_norm": float(np.linalg.norm(vector_array)),  # 벡터 크기 미리 계산
        }
        vector_documents.append(vector_doc)

    # 배치로 저장
    vector_collection.insert_many(vector_documents)

    return True
