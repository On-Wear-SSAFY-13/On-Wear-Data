from PIL import Image
from pydantic import BaseModel
from utils.logging import logger
from fastapi import (
    APIRouter,
    Depends,
    File,
    UploadFile,
    status,
)
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()


router = APIRouter(
    prefix=os.environ.get("API_GEN_PREFIX"),
    tags=["Image Generation"],
)


@router.get("/health")
async def health_check(isConnected: bool = False) -> dict:
    if isConnected:
        """
        SpringBoot와의 연결 테스트용 엔드포인트
        """
        logger.info("Connection with Spring Boot is successful!")

    logger.info("health check!")
    status_code = status.HTTP_200_OK
    return {
        "status": status_code,
        "message": "Service is healthy",
    }


@router.post("/test")
async def test(gram_img: UploadFile = File(...)):
    logger.info("test endpoint!")
    status_code = status.HTTP_200_OK
    return {
        "status": status_code,
        "timestamp": datetime.now(),
    }
