import asyncio
from utils.mysql import execute_query
from recommend.recommend_service import get_recommendations


async def warm_up():
    print("Starting warm-up...")
    query = "SELECT id FROM member"
    member_ids = await execute_query(query)
    print(member_ids)
    if member_ids is None:
        return

    await asyncio.gather(*[get_recommendations(member) for member in member_ids])
    print("Warm-up completed for all members.")
