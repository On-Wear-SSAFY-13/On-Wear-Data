import os
from dotenv import load_dotenv

load_dotenv()

from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    File,
    UploadFile,
    status,
)
from utils.logging import logger

from pydantic import BaseModel
from PIL import Image


router = APIRouter(
    prefix=os.environ.get("API_GEN_PREFIX"),
    tags=["Image Generation"],
)


@router.get("/health")
async def health_check():
    logger.info("health check!")
    status_code = status.HTTP_200_OK
    return {
        "status": status_code,
        "timestamp": datetime.now(),
    }


@router.post("/test")
async def test(gram_img: UploadFile = File(...)):
    logger.info("test endpoint!")
    status_code = status.HTTP_200_OK
    return {
        "status": status_code,
        "timestamp": datetime.now(),
    }
