from typing import Optional
from recommend.recommend_service import (
    build_vectors,
    get_popular_products,
    get_recommendations,
)
import os
from dotenv import load_dotenv
from fastapi import APIRouter, Query, status

from utils.vector_management import clear_vectors, get_vector_status, rebuild_vectors

load_dotenv()


router = APIRouter(
    prefix=os.environ.get("API_RECOMMEND_PREFIX"),
    tags=["Recommendation"],
)


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    return {
        "status": status.HTTP_200_OK,
        "message": "Recommend router is healthy",
    }


@router.get("", status_code=status.HTTP_200_OK)
async def recommend(
    member_id: Optional[int] = Query(
        None, description="사용자 ID (회원 정보가 없을 시 비회원 추천)"
    ),
    top_k: int = Query(10, description="추천 상품 수"),
):
    recommendations = []
    if member_id is not None:
        recommendations = get_recommendations(member_id, top_k)
    else:
        recommendations = get_popular_products(top_k)

    return {
        "status": status.HTTP_200_OK,
        "message": "Recommend successfully",
        "result": recommendations,
    }


# 벡터 관리 API들


@router.post("/vectors/build", status_code=status.HTTP_201_CREATED)
def create_recommendation_vectors():
    result = build_vectors()

    if result:
        return {"status": status.HTTP_201_CREATED, "message": "벡터 생성 완료"}
    else:
        return {
            "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": "벡터 생성 실패",
        }


@router.post("/vectors/rebuild", status_code=status.HTTP_201_CREATED)
async def rebuild_recommendation_vectors():
    """벡터 재생성 API - 상품 데이터 업데이트 후 호출"""
    result = rebuild_vectors()
    if result:
        return {"status": status.HTTP_201_CREATED, "message": "벡터 재생성 완료"}
    else:
        return {
            "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": "벡터 재생성 실패",
        }


@router.get("/vectors/status", status_code=status.HTTP_200_OK)
async def get_vectors_status():
    """벡터 상태 조회 API"""
    status_info = get_vector_status()
    return {
        "status": status.HTTP_200_OK,
        "message": "벡터 상태 조회 성공",
        "data": status_info,
    }


@router.delete("/vectors", status_code=status.HTTP_204_NO_CONTENT)
async def clear_recommendation_vectors():
    """벡터 데이터 삭제 API"""
    deleted_count = clear_vectors()
    return {
        "status": status.HTTP_204_NO_CONTENT,
        "message": f"벡터 데이터 {deleted_count}개 삭제 완료",
    }
