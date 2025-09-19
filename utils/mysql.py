import os
import aiomysql

from dotenv import load_dotenv

load_dotenv()

MYSQL_USER = os.getenv("MYSQL_USER")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
MYSQL_URL = os.getenv("MYSQL_URL")
MYSQL_DB_NAME = os.getenv("MYSQL_DB_NAME")
MYSQL_PORT = os.getenv("MYSQL_PORT")


async def execute_query(query, params=None):
    try:
        db = await aiomysql.connect(
            host=MYSQL_URL.split("//")[-1].split(":")[0],
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DB_NAME,
            port=int(MYSQL_PORT),
            cursorclass=aiomysql.cursors.DictCursor,
        )
        async with db.cursor() as cursor:
            await cursor.execute(query, params)
            if query.strip().upper().startswith(("INSERT", "UPDATE", "DELETE")):
                await db.commit()
            results = await cursor.fetchall()
            return results
    except:
        return None
    finally:
        cursor.close()
        db.close()
