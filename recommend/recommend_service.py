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
    prod_ids = [str(doc["id"]) for doc in ordered_docs]

    vector_docs = vectors_col.find(
        {"_id": {"$in": prod_ids}, "image_vector": {"$exists": True}},
        {"image_vector": 1},
    )

    pid_to_vec = {str(doc["_id"]): np.array(doc["image_vector"]) for doc in vector_docs}
    return pid_to_vec


def calculate_time_weighted_score(user_history):
    deltas = [
        user_history[i][1] - user_history[i - 1][1] for i in range(1, len(user_history))
    ]
    recency_scores = [1 / d if d > 0 else 1e9 for d in deltas]
    recency_scores.insert(0, recency_scores[0])

    return recency_scores


def calculate_user_vector(user_history, pid_to_vec, recency_scores):
    action_weights = {"like": 5, "view": 2}
    vec_length = next(iter(pid_to_vec.values())).shape[0]
    num = np.zeros(vec_length, dtype=float)
    weight_sum = 0.0

    for (e, _), t in zip(user_history, recency_scores):
        pid, action = e.split("_")
        if pid not in pid_to_vec:
            continue
        weight = action_weights.get(action, 1)
        vec = pid_to_vec[pid]
        num += weight * t * vec
        weight_sum += weight * t

    if weight_sum > 0:
        user_vec = num / weight_sum
        norm = np.linalg.norm(user_vec)
        if norm > 0:
            user_vec /= norm
        return user_vec

    return np.zeros(vec_length)


def calculate_user_history(user_history):
    if not user_history:
        return None
    cur_time = datetime.now()

    ordered_docs = get_ordered_docs(user_history)
    print("Get ordered docs:", (datetime.now() - cur_time).total_seconds())
    cur_time = datetime.now()

    pid_to_vec = get_pid_to_vec(ordered_docs)
    print("Get pid to vec:", (datetime.now() - cur_time).total_seconds())
    cur_time = datetime.now()
    recency_scores = calculate_time_weighted_score(user_history)
    print("Get recency scores:", (datetime.now() - cur_time).total_seconds())
    cur_time = datetime.now()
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
    print("!!")
    cur_time = datetime.now()
    data = get_user_history(member_id)
    print("Get user history:", (datetime.now() - cur_time).total_seconds())
    cur_time = datetime.now()

    if not data:
        return get_popular_products(page, size)

    user_vec = calculate_user_history(data)
    print("Get user vector:", (datetime.now() - cur_time).total_seconds())
    cur_time = datetime.now()
    chroma_results = get_results_from_chromadb(user_vec)
    print("Get results from ChromaDB:", (datetime.now() - cur_time).total_seconds())
    cur_time = datetime.now()
    products = get_products_from_ids(chroma_results["ids"][0])
    print("Get products from IDs:", (datetime.now() - cur_time).total_seconds())
    cur_time = datetime.now()

    styleTags = Counter()
    for prod in products:
        for tag in prod.get("styleList", []):
            styleTags[tag["name"]] += 1
    print("Count style tags:", (datetime.now() - cur_time).total_seconds())

    return {
        "recommended_products": products,
        "styleTags": styleTags.most_common(3),
        "pagination": {
            "current_page": page,
            "page_size": size,
            "total_items": 0,
            "total_pages": 0,
            "has_next": False,
            "has_previous": False,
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

    formatted_products = [
        {
            "productId": p.get("id", ""),
            "productName": p.get("name", ""),
            "productBrand": p.get("brand", ""),
            "productPrice": p.get("price", 0),
            "productImageUrl": p.get("thumbnail", ""),
            "productUrl": p.get("originUrl", ""),
            "styleList": p.get("styleList", []),
        }
        for p in paginated_products
    ]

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
