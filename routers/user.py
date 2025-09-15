from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, AwareDatetime
from typing import List, Optional
from datetime import datetime

from vectorizer.products_to_user import create_user_profile_vector_logic

router = APIRouter(prefix="/user-data", tags=["User Profile"])

class UserAction(BaseModel):
    userId: str
    timestamp: AwareDatetime = datetime.now()
    actionType: str
    itemId: Optional[str] = None
    searchTerm: Optional[str] = None

@router.post("/save")
def save_user_profile_vector(actions: List[UserAction]):
    try:
        result = create_user_profile_vector_logic(actions)
        return result
    except Exception as e:
        # 예외 처리
        raise HTTPException(status_code=500, detail=str(e))
