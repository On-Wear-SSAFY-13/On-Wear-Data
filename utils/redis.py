import redis
from dotenv import load_dotenv
import os

load_dotenv()

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)


def connect_redis():
    return redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        decode_responses=True,  # 디코딩된 문자열 수신
    )


def set_sorted_set(key, mapping):
    r = connect_redis()
    r.zadd(key, mapping)


def get_sorted_set(key):
    r = connect_redis()
    return r.zrange(key, 0, -1, withscores=True)


def set_hashes(key, mapping):
    r = connect_redis()
    r.hset(key, mapping=mapping)


def get_hashes(key):
    r = connect_redis()
    return r.hgetall(key)


def set_list(key, values):
    r = connect_redis()
    r.rpush(key, *values)


def get_list(key):
    r = connect_redis()
    return r.lrange(key, 0, -1)


def delete_key(key):
    r = connect_redis()
    r.delete(key)
