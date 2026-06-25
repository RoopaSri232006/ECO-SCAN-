import os
import sqlite3
import urllib.parse
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Database Paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SQLITE_DB_PATH = os.path.join(BASE_DIR, 'database', 'ecoscan.db')

# MySQL credentials
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME")
DB_PORT = 3306

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL:
    try:
        # Standardize scheme for urlparse
        clean_url = DATABASE_URL.replace("mysql+pymysql", "mysql")
        parsed = urllib.parse.urlparse(clean_url)
        DB_HOST = parsed.hostname or DB_HOST
        DB_PORT = parsed.port or DB_PORT
        DB_USER = parsed.username or DB_USER
        if parsed.password:
            DB_PASSWORD = urllib.parse.unquote(parsed.password)
        DB_NAME = parsed.path.lstrip('/') or DB_NAME
    except Exception as e:
        print(f"Error parsing DATABASE_URL: {e}")

_use_mysql = False
_mysql_tested = False

def get_connection():
    global _use_mysql, _mysql_tested, DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, DB_PORT
    
    # If MySQL is not active, dynamically re-read config and try connecting
    if not _use_mysql:
        env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.env'))
        load_dotenv(dotenv_path=env_path, override=True)
        DATABASE_URL = os.getenv("DATABASE_URL")
        if DATABASE_URL:
            try:
                clean_url = DATABASE_URL.replace("mysql+pymysql", "mysql")
                parsed = urllib.parse.urlparse(clean_url)
                DB_HOST = parsed.hostname or DB_HOST
                DB_PORT = parsed.port or DB_PORT
                DB_USER = parsed.username or DB_USER
                if parsed.password:
                    DB_PASSWORD = urllib.parse.unquote(parsed.password)
                DB_NAME = parsed.path.lstrip('/') or DB_NAME
            except Exception as e:
                print(f"Error dynamically parsing DATABASE_URL: {e}")
        else:
            DB_HOST = os.getenv("DB_HOST", DB_HOST)
            DB_USER = os.getenv("DB_USER", DB_USER)
            DB_PASSWORD = os.getenv("DB_PASSWORD", DB_PASSWORD)
            DB_NAME = os.getenv("DB_NAME", DB_NAME)

        if DB_USER and DB_NAME and DB_NAME.strip():
            try:
                import mysql.connector
                print(f"Attempting MySQL connection: host={DB_HOST}, user={DB_USER}, db={DB_NAME}, password_length={len(DB_PASSWORD) if DB_PASSWORD else 0}")
                conn = mysql.connector.connect(
                    host=DB_HOST,
                    user=DB_USER,
                    password=DB_PASSWORD,
                    database=DB_NAME,
                    port=DB_PORT
                )
                _use_mysql = True
                _mysql_tested = True
                print("Successfully dynamically connected to MySQL database.")
                return conn
            except Exception as e:
                if not _mysql_tested:
                    print(f"MySQL dynamic connection failed: {e}. Using SQLite fallback.")
                    _mysql_tested = True
        else:
            if not _mysql_tested:
                print("MySQL credentials not configured. Using SQLite database.")
                _mysql_tested = True

    if _use_mysql:
        try:
            import mysql.connector
            conn = mysql.connector.connect(
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME,
                port=DB_PORT
            )
            return conn
        except Exception as e:
            print(f"MySQL connection lost: {e}. Attempting temporary fallback to SQLite.")
            
    # SQLite Fallback
    os.makedirs(os.path.dirname(SQLITE_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    print(f"Initializing database using {'MySQL' if _use_mysql else 'SQLite'}...")
    
    if _use_mysql:
        # MySQL Syntax
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INT AUTO_INCREMENT PRIMARY KEY,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            item_name VARCHAR(255) NOT NULL,
            category VARCHAR(100) NOT NULL,
            recyclable VARCHAR(50) NOT NULL,
            instructions TEXT NOT NULL
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INT AUTO_INCREMENT PRIMARY KEY,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            user_message TEXT NOT NULL,
            bot_response TEXT NOT NULL
        )
        """)
    else:
        # SQLite Syntax
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            recyclable TEXT NOT NULL,
            instructions TEXT NOT NULL
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            user_message TEXT NOT NULL,
            bot_response TEXT NOT NULL
        )
        """)
        
    conn.commit()
    conn.close()
    print("Database initialization complete.")

def log_scan(item_name, category, recyclable, instructions):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if _use_mysql:
            cursor.execute(
                "INSERT INTO scans (item_name, category, recyclable, instructions) VALUES (%s, %s, %s, %s)",
                (item_name, category, recyclable, instructions)
            )
        else:
            cursor.execute(
                "INSERT INTO scans (item_name, category, recyclable, instructions) VALUES (?, ?, ?, ?)",
                (item_name, category, recyclable, instructions)
            )
        conn.commit()
    except Exception as e:
        print(f"Error logging scan: {e}")
    finally:
        conn.close()

def log_conversation(user_message, bot_response):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if _use_mysql:
            cursor.execute(
                "INSERT INTO conversations (user_message, bot_response) VALUES (%s, %s)",
                (user_message, bot_response)
            )
        else:
            cursor.execute(
                "INSERT INTO conversations (user_message, bot_response) VALUES (?, ?)",
                (user_message, bot_response)
            )
        conn.commit()
    except Exception as e:
        print(f"Error logging conversation: {e}")
    finally:
        conn.close()

def get_recent_scans(limit=10):
    conn = get_connection()
    cursor = conn.cursor()
    scans = []
    try:
        if _use_mysql:
            cursor.execute("SELECT id, timestamp, item_name, category, recyclable, instructions FROM scans ORDER BY timestamp DESC LIMIT %s", (limit,))
            rows = cursor.fetchall()
            for r in rows:
                scans.append({
                    'id': r[0],
                    'timestamp': r[1].strftime("%Y-%m-%d %H:%M:%S") if isinstance(r[1], datetime) else str(r[1]),
                    'item_name': r[2],
                    'category': r[3],
                    'recyclable': r[4],
                    'instructions': r[5]
                })
        else:
            cursor.execute("SELECT id, timestamp, item_name, category, recyclable, instructions FROM scans ORDER BY timestamp DESC LIMIT ?", (limit,))
            rows = cursor.fetchall()
            for r in rows:
                scans.append({
                    'id': r['id'],
                    'timestamp': r['timestamp'],
                    'item_name': r['item_name'],
                    'category': r['category'],
                    'recyclable': r['recyclable'],
                    'instructions': r['instructions']
                })
    except Exception as e:
        print(f"Error retrieving scans: {e}")
    finally:
        conn.close()
    return scans

def get_recent_conversations(limit=20):
    conn = get_connection()
    cursor = conn.cursor()
    chats = []
    try:
        if _use_mysql:
            cursor.execute("SELECT id, timestamp, user_message, bot_response FROM conversations ORDER BY timestamp ASC LIMIT %s", (limit,))
            rows = cursor.fetchall()
            for r in rows:
                chats.append({
                    'id': r[0],
                    'timestamp': r[1].strftime("%Y-%m-%d %H:%M:%S") if isinstance(r[1], datetime) else str(r[1]),
                    'user_message': r[2],
                    'bot_response': r[3]
                })
        else:
            cursor.execute("SELECT id, timestamp, user_message, bot_response FROM conversations ORDER BY timestamp ASC LIMIT ?", (limit,))
            rows = cursor.fetchall()
            for r in rows:
                chats.append({
                    'id': r['id'],
                    'timestamp': r['timestamp'],
                    'user_message': r['user_message'],
                    'bot_response': r['bot_response']
                })
    except Exception as e:
        print(f"Error retrieving conversations: {e}")
    finally:
        conn.close()
    return chats
