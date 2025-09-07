import json
import re

from datetime import datetime
from crawl.dto import crawl_res, crawl_req
from utils.crawl.gemini import get_list
from utils.logging import logger


def output_json(path, json_list):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(json_list, f, ensure_ascii=False, indent=4, default=str)
    except Exception as e:
        raise Exception(f"Error writing JSON to {path}: {e}")


def parsing(
    json_list,
    category,
) -> crawl_res.CrawlRes:
    json_list = json.loads(json_list)

    return_data = []

    data = json_list.get("data")
    items = data.get("list")

    for item in items:
        # GEMINI API로부터 카테고리와 스타일 리스트를 받아온다.
        try:
            category_list, style_list = get_list(
                category,
                item.get("thumbnail")
            )
        except:
            # 오류 발생 시 해당 아이템은 건너뛴다.
            logger.error(f"Error processing item {item.get('goodsNo')}")
            continue

        good = {}
        good["id"] = item.get("goodsNo")
        good["name"] = item.get("goodsName")
        good["thumbnail"] = item.get("thumbnail")
        good["gender"] = item.get("displayGenderText")
        good["brand_en"] = item.get("brand")
        good["brand"] = item.get("brandName")
        good["category"] = category_list
        good["style"] = style_list
        good["price"] = item.get("normalPrice")
        good["origin_url"] = item.get("goodsLinkUrl")
        good["crawled_at"] = datetime.now()

        return_data.append(good)

    return return_data


def get_int_value(value):
    return int(re.sub(r"[^0-9]", "", value))
