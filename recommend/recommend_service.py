import random
import os
from utils.mongo import connect_collection
from utils.redis import get_user_history
from dotenv import load_dotenv

load_dotenv()

CHROMADB_URL = os.getenv("CHROMADB_URL")


def get_recommendations(member_id: int, page: int = 0, size: int = 10):
    user_history = get_user_history(member_id)

    if not user_history:
        return get_popular_products(page, size)

    """
    todo: 유저 히스토리를 바탕으로 추천 로직 구현

    1. 상품 번호 * 행동(like 5,  goDeatil 2) ← heuristic하게 점수 책정
    2. score(시간) ⇒ 시간 간격을 기준으로 가중치 부여(역수) 현재와 가까울 수록 높은 가중치를 부여 ⇒ softmax()
    """
    pass


def get_popular_products(page=0, size=10):
    """인기상품 조회 (rank 기준)"""
    limit_per_collection = max(page * size, 100)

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
