from pydantic import BaseModel
from typing import List


class ParsingGoodRes(BaseModel):
    id: int
    name: str
    thumbnail: str
    gender: str
    brand_en: str
    brand: str
    category: str
    price: int
    origin_url: str
    crawled_at: str


class CrawlRes(BaseModel):
    status: int
    message: str
    data: List[ParsingGoodRes] = []
