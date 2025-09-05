import json
import random
import requests
import os
import time
from dotenv import load_dotenv

from utils.crawl.mongo import upload_bulk_data
from utils.crawl.parse_data import output_json, parsing
from utils.logging import logger

load_dotenv()

urls_str = os.environ.get("CRAWLING_DICT")
urls = json.loads(urls_str)

headers_str = os.environ.get("REQUEST_HEADER")
headers = json.loads(headers_str)


def start() -> dict:
    data_list = []
    category = ""

    if not urls:
        raise ValueError("CRAWLING_DICT is not set in environment variables")

    if not headers:
        raise ValueError("REQUEST_HEADER is not set in environment variables")

    for key, url in urls.items():
        data_list = []
        category = key.split("/")[-1]
        for i in range(1, 11):
            time.sleep(random.randint(1, 5))
            data = crawl(url + f"&page={i}")
            parsed_data = parsing(data, category)
            data_list.extend(parsed_data)

        path_info = os.path.dirname(os.path.abspath(__file__)) + "/data"

        if not os.path.exists(path_info):
            os.makedirs(path_info)

        output_json(
            path=f"{path_info}/{category}_data.json",
            json_list=data_list,
        )
        upload_bulk_data(
            collection_name=key,
            datas=data_list,
        )

    return_data = data_list[0]
    return_data.pop("_id", None)

    return return_data


def crawl(page: str) -> str:
    response = requests.get(page, headers=headers)
    if response.status_code == 200:
        logger.info(f"Successfully fetched data from {page}")
        return response.text

    logger.warning(
        f"Failed to fetch data from {page}, status code: {response.status_code}"
    )

    raise Exception(
        f"Failed to fetch data from {page}, status code: {response.status_code}"
    )
