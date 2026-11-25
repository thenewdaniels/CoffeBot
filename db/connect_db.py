import aiosqlite
import os

project_dir = os.path.dirname(os.path.dirname(__file__))
db_path = os.path.join(project_dir, 'db', 'database.db')


async def get_connection():
    connect = await aiosqlite.connect(db_path, check_same_thread=False)
    cursor = await connect.cursor()
    return connect, cursor

class DatabaseConnection:
    def __init__(self):
        project_dir = os.path.dirname(os.path.dirname(__file__))
        db_path = os.path.join(project_dir, 'db', 'database.db')
        self.db_path = db_path
        self.connection = None

    async def __aenter__(self):
        self.connection = await aiosqlite.connect(self.db_path)
        self.cursor = await self.connection.cursor()
        return self.connection, self.cursor

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.connection.commit()
        await self.connection.close()