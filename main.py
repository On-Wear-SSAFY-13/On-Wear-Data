from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional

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
    user_profile_vector = create_user_profile_vector_logic(actions)

    return{"user_profile_vector":user_profile_vector.tolist()}