import json
import re

from datetime import datetime
from crawl.dto import crawl_res, crawl_req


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
        good = {}
        good["id"] = item.get("goodsNo")
        good["name"] = item.get("goodsName")
        good["thumbnail"] = item.get("thumbnail")
        good["gender"] = item.get("displayGenderText")
        good["brand_en"] = item.get("brand")
        good["brand"] = item.get("brandName")
        good["category"] = category
        good["price"] = item.get("normalPrice")
        good["origin_url"] = item.get("goodsLinkUrl")
        good["crawled_at"] = datetime.now()

        return_data.append(good)

    return return_data


def get_int_value(value):
    return int(re.sub(r"[^0-9]", "", value))
