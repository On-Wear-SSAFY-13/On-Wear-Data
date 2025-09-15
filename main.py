"""
FastAPI 서버 실행 시 필요한 필수 라이브러리 및 모듈 임포트
"""

import uvicorn
import os
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import List, Optional
from vectorizer.products_to_user import create_user_profile_vector_logic


from crawl import crawl_router
from gen import gen_router
from recommend import recommend_router

load_dotenv()

"""
실행에 필요한 라우터 모듈 임포트
라우터란 SpringBoot의 Controller와 유사한 개념
"""

"""
FastAPI 애플리케이션 인스턴스 생성

- title: API 제목
- description: API 설명
- version: API 버전
- docs_url: Swagger UI 문서 경로
- redoc_url: ReDoc 문서 경로
- openapi_url: OpenAPI 스펙 경로
- debug: 디버그 모드 활성화 여부
- openapi_tags: OpenAPI 태그 설정
"""
app = FastAPI(
    title="Image Generation API",
    description="Stable Diffusion 기반 이미지 생성 API",
    version="0.1.0",
    # docs_url=os.environ.get("API_DOCS_URL"),
    # redoc_url=os.environ.get("API_REDOC_URL"),
    # openapi_url=os.environ.get("API_OPENAPI_URL"),
    debug=True,
    openapi_tags=[
        {
            "name": "Image Generation",
            "description": "이미지 생성 관련 API",
        }
    ],
)

"""
CORS 설정

CORS(Cross-Origin Resource Sharing)는 웹 애플리케이션이 다른 도메인에서 리소스를 요청할 수 있도록 허용하는 메커니즘
현재 설정은 모든 도메인에서의 접근을 허용 (개발 단계)
실제 서비스 환경에서는 보안 강화를 위해 특정 도메인만 허용하도록 설정 변경 필요
ex. 
(
  allow_origins=["https://yourdomain.com", "https://anotherdomain.com"],
  allow_credentials=True,
  allow_methods=["POST"],
  allow_headers=["*"],
)
"""
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

"""
라우터 등록
"""
app.include_router(gen_router.router, prefix=os.environ.get("API_ROOT_PREFIX"))
app.include_router(crawl_router.router,
                   prefix=os.environ.get("API_ROOT_PREFIX"))
app.include_router(recommend_router.router,
                   prefix=os.environ.get("API_ROOT_PREFIX"))

"""
FastAPI 애플리케이션 실행
- host: 서버 호스트 (localhost) => 실제 서비스 시 해당 IP로 변경 필요
- port: 서버 포트 (8000)
- log_level: 로그 레벨 (info)
- reload: 코드 변경 시 자동 재시작 (개발 환경에서 유용) => 실제 서비스 시 False로 변경 필요
- workers: 워커 프로세스 수 (1)
"""
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="localhost",
        port=8000,
        reload=False,
        workers=1,
    )


