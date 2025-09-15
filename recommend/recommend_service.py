from datetime import datetime
import numpy as np
import pickle
import os

import pymongo
from utils.mysql import execute_query
from utils.mongo import connect_collection
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

from utils.vectorize_and_save import get_final_vectors


# 전역 캐시 변수
_product_vectors_cache = None
_product_ids_cache = None
_vectorizer_cache = None


def get_user_likes(member_id):
    """MySQL에서 사용자가 찜한 상품 ID 목록 조회"""
    query = "SELECT product_id FROM like_product WHERE member_id = %s"
    results = execute_query(query, (member_id,))
    if results is not None:
        return [row["product_id"] for row in results]
    return []


def get_product_vectors():
    """MongoDB에서 상품 데이터를 가져와 벡터화 - 캐시 적용"""
    global _product_vectors_cache, _product_ids_cache, _vectorizer_cache

    # 캐시된 데이터가 있으면 반환
    if _product_vectors_cache is not None:
        return _product_vectors_cache, _product_ids_cache, _vectorizer_cache

    # 파일 캐시 확인
    cache_file = "product_vectors_cache.pkl"
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "rb") as f:
                data = pickle.load(f)
                _product_vectors_cache = data["vectors"]
                _product_ids_cache = data["ids"]
                _vectorizer_cache = data["vectorizer"]
                return _product_vectors_cache, _product_ids_cache, _vectorizer_cache
        except:
            pass

    collection = connect_collection("products")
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

    # 간단한 벡터화 방식으로 변경 (TF-IDF 사용)
    product_features = []
    product_ids = []

    for product in products:
        # 텍스트 특성들을 하나의 문자열로 결합
        features = []

        """
        브랜드, 카테고리, 스타일, 세부카테고리 등을 텍스트로 변환
        스타일과 세부카테고리는 비율에 따라 가중치를 주어 반복
        20% 단위로 1회 이상 반복
        0-19%: 1회, 20-39%: 2회, 40-59%: 3회, 60-79%: 4회, 80-100%: 5회
        """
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

    """
    TF-IDF 벡터화 적용
    max_features=500으로 제한하여 메모리 사용량 조절
    stop_words=None으로 설정하여 한국어 불용어 제거는 하지 않음
    500차원 벡터는 메모리와 성능의 균형을 맞추기 위함
    현재 500차원은 임시 값이므로 조정하면서 테스트 필요
    """
    vectorizer = TfidfVectorizer(max_features=500, stop_words=None)

    """
    모든 상품에 대해 벡터화 수행
    """
    product_vectors = vectorizer.fit_transform(product_features)

    # 캐시에 저장
    _product_vectors_cache = product_vectors
    _product_ids_cache = product_ids
    _vectorizer_cache = vectorizer

    # 파일로 캐시 저장
    cache_data = {
        "vectors": product_vectors,
        "ids": product_ids,
        "vectorizer": vectorizer,
    }

    try:
        with open(cache_file, "wb") as f:
            pickle.dump(cache_data, f)
    except:
        pass

    return product_vectors, product_ids, vectorizer


def get_product_by_id(product_id):
    """특정 상품 ID로 상품 정보 조회 - 캐시 적용"""

    collection = connect_collection("products")
    product = collection.find_one({"id": product_id})

    return product


def calculate_user_preference_vector(liked_product_ids):
    """여러 찜 상품으로부터 사용자 선호도 벡터 계산"""
    product_vectors, product_ids, vectorizer = get_product_vectors()

    if not liked_product_ids:
        return None, None, None

    liked_indices = []
    for product_id in liked_product_ids:
        try:
            idx = product_ids.index(product_id)
            liked_indices.append(idx)
        except ValueError:
            continue

    if not liked_indices:
        return None, None, None

    liked_vectors = product_vectors[liked_indices].toarray()

    user_preference_vector = np.mean(liked_vectors, axis=0)

    user_preference_vector = user_preference_vector.reshape(1, -1)

    return user_preference_vector, product_vectors, product_ids


def get_recommendations(member_id, top_k=10):
    """DB에 저장된 벡터를 사용한 빠른 추천"""
    liked_products = get_user_likes(member_id)
    if not liked_products:
        return {
            "recommended_products": [],
            "message": "찜한 상품이 없어서 추천할 수 없습니다.",
        }

    # DB에서 벡터 로드하여 사용자 선호도 계산
    user_vector, product_vectors, product_ids = (
        calculate_user_preference_vector_from_db(liked_products)
    )

    if user_vector is None:
        return {
            "recommended_products": [],
            "message": "벡터 데이터를 찾을 수 없습니다. 벡터를 다시 생성해주세요.",
        }

    # 유사도 계산 (이미 dense 배열이므로 toarray() 불필요)
    similarities = cosine_similarity(user_vector, product_vectors).flatten()

    # 찜한 상품들 제외
    liked_indices_set = set()
    for product_id in liked_products:
        try:
            liked_indices_set.add(product_ids.index(product_id))
        except ValueError:
            continue

    # 유사도 순으로 정렬하되 찜한 상품 제외
    candidate_indices = []
    for i in range(len(similarities)):
        if i not in liked_indices_set:
            candidate_indices.append((i, similarities[i]))

    # 상위 k개 선택
    candidate_indices.sort(key=lambda x: x[1], reverse=True)
    top_indices = candidate_indices[:top_k]

    # 상품 정보 조회
    recommendations = []
    for idx, similarity in top_indices:
        product_id = product_ids[idx]
        product_info = get_product_by_id(product_id)
        if product_info:
            recommendations.append(
                {
                    "product_id": product_id,
                    "similarity_score": float(similarity),
                    "name": product_info.get("name", ""),
                    "brand": product_info.get("brand", ""),
                    "price": product_info.get("price", 0),
                    "thumbnail": product_info.get("thumbnail", ""),
                    "originUrl": product_info.get("originUrl", ""),
                    "subCategory": product_info.get("subCategory", ""),
                    "styleList": product_info.get("styleList", []),
                }
            )

    result = {
        "recommended_products": recommendations,
        "user_liked_products": liked_products,
        "total_candidates": len(candidate_indices),
        "message": f"{len(recommendations)}개 상품을 추천했습니다.",
    }

    return result


def get_popular_products(top_k=10):
    """인기상품 조회 (rank 기준)"""
    collection = connect_collection("products")

    popular_products = list(
        collection.find(
            {"rank": {"$exists": True, "$ne": None, "$gt": 0}},
            {
                "id": 1,
                "name": 1,
                "brand": 1,
                "price": 1,
                "thumbnail": 1,
                "subCategory": 1,
                "styleList": 1,
                "rank": 1,
                "originUrl": 1,
            },
        )
        .sort("rank", 1)
        .limit(top_k)
    )

    # 응답 형식 맞추기
    formatted_products = []
    for product in popular_products:
        formatted_products.append(
            {
                "product_id": product.get("id", ""),
                "name": product.get("name", ""),
                "brand": product.get("brand", ""),
                "price": product.get("price", 0),
                "thumbnail": product.get("thumbnail", ""),
                "originUrl": product.get("originUrl", ""),
                "subCategory": product.get("subCategory", ""),
                "styleList": product.get("styleList", []),
            }
        )

    return {
        "recommended_products": formatted_products,
        "total_candidates": len(formatted_products),
        "message": f"인기상품 {len(formatted_products)}개를 조회했습니다.",
    }


def clear_cache():
    """캐시 초기화"""
    global _product_vectors_cache, _product_ids_cache, _vectorizer_cache
    _product_vectors_cache = None
    _product_ids_cache = None
    _vectorizer_cache = None

    # 파일 캐시 삭제
    if os.path.exists("product_vectors_cache.pkl"):
        os.remove("product_vectors_cache.pkl")


def get_vectors_from_db():
    """DB에서 벡터 데이터 로드"""
    vector_collection = connect_collection("product_vectors")

    # 메타데이터 로드
    metadata = vector_collection.find_one({"type": "metadata"})
    if not metadata:
        return None, None, None

    # 벡터 데이터 로드
    vector_docs = list(vector_collection.find({"type": "vector"}))
    if not vector_docs:
        return None, None, None

    # 벡터 매트릭스 재구성
    product_ids = []
    vectors = []

    for doc in vector_docs:
        product_ids.append(doc["product_id"])
        vectors.append(doc["vector"])  # 리스트 형태의 벡터

    product_vectors = np.array(vectors)  # numpy 배열로 변환

    return product_vectors, product_ids, metadata


def calculate_user_preference_vector_from_db(liked_product_ids):
    """DB의 벡터 데이터를 사용하여 사용자 선호도 벡터 계산"""

    # DB에서 벡터 로드
    product_vectors, product_ids, metadata = get_vectors_from_db()

    if product_vectors is None:
        return None, None, None

    if not liked_product_ids:
        return None, None, None

    # 찜한 상품들의 인덱스 찾기
    liked_indices = []
    for product_id in liked_product_ids:
        try:
            idx = product_ids.index(product_id)
            liked_indices.append(idx)
        except ValueError:
            continue

    if not liked_indices:
        return None, None, None

    # 찜한 상품들의 벡터 추출
    liked_vectors = product_vectors[liked_indices]

    # 평균 벡터 계산 (사용자 선호도 벡터)
    user_preference_vector = np.mean(liked_vectors, axis=0)

    return user_preference_vector.reshape(1, -1), product_vectors, product_ids


def check_vectors_exist():
    """벡터 데이터가 DB에 존재하는지 확인"""
    vector_collection = connect_collection("product_vectors")
    metadata = vector_collection.find_one({"type": "metadata"})
    vector_count = vector_collection.count_documents({"type": "vector"})

    if metadata and vector_count > 0:
        return True
    else:
        return False


def build_vectors():
    sbert_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    collection = connect_collection("products")
    all_items = list(collection.find({}))
    item_vectors = get_final_vectors(all_items, sbert_model)

    if item_vectors:
        save_vectors_to_mongo(item_vectors)
        clear_cache()

        return True
    return False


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
