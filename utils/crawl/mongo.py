import pymongo
import os
from dotenv import load_dotenv

load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME")


def connect_db():
    client = pymongo.MongoClient(MONGO_URI)
    db = client[DATABASE_NAME]
    return db


def connect_collection(collection_name):
    db = connect_db()
    collection = db[collection_name]
    return collection


def read_collection_data(collection):
    return list(collection.find())


def upload_data(collection_name, data):
    try:
        collection = connect_collection(collection_name)
        collection.insert_one(data)
        return "success"
    except Exception as e:
        print(f"Error uploading data to {collection_name}: {e}")
        return "failed"


def upload_bulk_data(collection_name, datas):
    try:
        collection = connect_collection(collection_name)
        collection.insert_many(datas)
        return "success"
    except Exception as e:
        print(f"Error uploading bulk data to {collection_name}: {e}")
        return "failed"


def update_data(collection, _id, new_data):
    try:
        query = {"_id": _id}
        collection.update_one(query, {"$set": new_data})
        return "success"
    except Exception as e:
        print(f"Error updating data in {collection.name}: {e}")
        return "failed"
