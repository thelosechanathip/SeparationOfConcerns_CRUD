import mysql.connector
from mysql.connector import Error

class DatabaseManager:
    def __init__(self):
        self.host = "localhost"
        self.user = "root"
        self.password = "ittutap@zz110983"
        self.database = "company_db"
        self.connection = None

    def connect(self):
        """สร้างการเชื่อมต่อฐานข้อมูล"""
        try:
            self.connection = mysql.connector.connect(
                host = self.host,
                user = self.user,
                password = self.password,
                database = self.database,
                use_pure = True
            )
            return self.connection
        except Error as e:
            print(f"Error connecting to MariaDB: {e}")
            return None
    
    def close(self):
        """ปิดการเชื่อมต่อ"""
        if self.connection and self.connection.is_connected():
            self.connection.close()