from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import os
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from app.vectorizer.products_to_user import create_user_profile_vector_logic

app = FastAPI()

class UserAction(BaseModel):
    userId: str
    timestamp: str
    actionType: str
    itemId: Optional[str] = None
    searchTerm: Optional[str] = None


@app.post("/user-data/save")
def create_user_profile_vector_api(actions: List[UserAction]):
    try: 
        result = create_user_profile_vector_logic(actions)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))