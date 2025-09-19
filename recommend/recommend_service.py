import random
import os
from typing import Counter

import numpy as np
from utils.chroma import get_results_from_chromadb
from utils.mongo import connect_collection
from utils.redis import get_user_history
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

CHROMADB_URL = os.getenv("CHROMADB_URL")

products_col = connect_collection("products")
vectors_col = connect_collection("new_products_vector")


def get_ordered_docs(user_history):
    event_product_ids = [v.split("_")[0] for v, _ in user_history]

    docs = list(products_col.find({"id": {"$in": event_product_ids}}))

    ordered_docs = [
        next(doc for doc in docs if doc["id"] == eid) for eid in event_product_ids
    ]
    return ordered_docs


def get_pid_to_vec(ordered_docs):
    pid_to_vec = {}

    for doc in ordered_docs:
        prod_id = str(doc["id"])  # 사람이 보는 상품 id (event 기준)
        prod_oid = doc["_id"]  # products._id (new_products_vector.product_id 참조)

        vector_doc = vectors_col.find_one(
            {"_id": prod_id, "image_vector": {"$exists": True}},
        )

        if not vector_doc:
            continue

        pid_to_vec[prod_id] = np.array(vector_doc["image_vector"])

    return pid_to_vec


def calculate_time_weighted_score(user_history):
    deltas = [
        user_history[i][1] - user_history[i - 1][1] for i in range(1, len(user_history))
    ]
    recency_scores = [1 / d if d > 0 else 1e9 for d in deltas]
    recency_scores.insert(0, recency_scores[0])

    return recency_scores


def calculate_user_vector(user_history, pid_to_vec, recency_scores):
    num = np.zeros_like(next(iter(pid_to_vec.values())), dtype=float)
    weight_sum = 0.0

    for (e, _), t in zip(user_history, recency_scores):
        pid, action = e.split("_")
        if pid not in pid_to_vec:
            continue

        action = 5 if action == "like" else 2
        vec = pid_to_vec[pid]
        num += action * t * vec
        weight_sum += action * t

    user_vec = num / weight_sum if weight_sum > 0 else num

    if np.linalg.norm(user_vec) > 0:
        user_vec = user_vec / np.linalg.norm(user_vec)

    return user_vec


def calculate_user_history(user_history):
    """
    1. 상품 번호 * 행동(like 5,  goDeatil 2) ← heuristic하게 점수 책정
    2. score(시간) ⇒ 시간 간격을 기준으로 가중치 부여(역수) 현재와 가까울 수록 높은 가중치를 부여 ⇒ softmax()
    """

    if not user_history:
        return None

    ordered_docs = get_ordered_docs(user_history)

    pid_to_vec = get_pid_to_vec(ordered_docs)
    recency_scores = calculate_time_weighted_score(user_history)
    user_vec = calculate_user_vector(user_history, pid_to_vec, recency_scores)

    return user_vec


def get_products_from_ids(ids):
    find_args = {
        "_id": 0,
        "id": 1,
        "thumbnail": 1,
        "brand": 1,
        "name": 1,
        "price": 1,
        "originUrl": 1,
        "styleList": 1,
    }

    products = list(products_col.find({"id": {"$in": ids}}, find_args))

    return products


def get_recommendations(member_id: int, page: int = 0, size: int = 10):
    # 함수 시작 시간
    total_start_time = datetime.now()
    data = get_user_history(member_id)

    if not data:
        return get_popular_products(page, size)

    user_vec = calculate_user_history(data)
    chroma_results = get_results_from_chromadb(user_vec)

    # 페이지네이션 시작
    total_items = len(chroma_results["ids"][0])
    start_idx = page * size
    end_idx = start_idx + size
    paginated_ids = chroma_results["ids"][0][start_idx:end_idx]

    # 페이지네이션된 id로 MongoDB 조회
    products = get_products_from_ids(paginated_ids)

    styleTags = Counter()
    for prod in products:
        for tag in prod.get("styleList", []):
            styleTags[tag["name"]] += 1
    
    total_pages = (total_items + size - 1) // size
    
    # 함수 종료 시간
    total_end_time = datetime.now()
    print(f"---------총 소요 시간: {total_end_time - total_start_time}----------")

    return {
        "recommended_products": products,
        "styleTags": styleTags.most_common(3),
        "pagination": {
            "current_page": page,
            "page_size": size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_next": end_idx < total_items,
            "has_previous": page > 0,
        },
    }


def get_popular_products(page=0, size=10):
    """인기상품 조회 (rank 기준)"""
    limit_per_collection = max(page * size, 50)

    find_args = {
        "id": 1,
        "name": 1,
        "brand": 1,
        "price": 1,
        "thumbnail": 1,
        "subCategory": 1,
        "styleList": 1,
        "originUrl": 1,
    }

    # 각 컬렉션에서 100개 가져오기
    collection1 = connect_collection("upper")
    collection2 = connect_collection("lower")
    upper_products = list(collection1.find({}, find_args).limit(limit_per_collection))
    lower_products = list(collection2.find({}, find_args).limit(limit_per_collection))

    all_products = upper_products + lower_products  # 두 컬렉션의 상품을 합치기
    random.shuffle(all_products)  # 랜덤으로 섞기

    # 페이징 처리
    total_items = len(all_products)
    total_pages = (total_items + size - 1) // size
    start_index = page * size
    end_index = start_index + size
    paginated_products = all_products[start_index:end_index]

    formatted_products = []
    for product in paginated_products:
        formatted_products.append(
            {
                "productId": product.get("id", ""),
                "productName": product.get("name", ""),
                "productBrand": product.get("brand", ""),
                "productPrice": product.get("price", 0),
                "productImageUrl": product.get("thumbnail", ""),
                "productUrl": product.get("originUrl", ""),
                "styleList": product.get("styleList", []),
            }
        )

    return {
        "recommended_products": formatted_products,
        "pagination": {
            "current_page": page,
            "page_size": size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_next": end_index < total_items,
            "has_previous": page > 1,
        },
    }
