from pydantic import BaseModel
from typing import List


class ParsingGoodRes(BaseModel):
    id: str
    rank: int
    name: str
    thumbnail: str
    brand_en: str
    brand: str
    price: int
    category: str
    subCategory: str
    categoryList: List[dict]
    styleList: List[dict]
    origin_url: str
    crawled_at: str


class CrawlRes(BaseModel):
    status: int
    message: str
    data: List[ParsingGoodRes] = []
