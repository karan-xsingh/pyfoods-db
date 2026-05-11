#db.py
#  SWIFTBITE DASHBOARD — db.py
#  Database connection file
#  Save this as: SwiftBite_Dashboard/db.py
# ============================================================

import pymysql
import pymongo

# ============================================================
#  MYSQL CONFIG
#  ⚠️ Change MYSQL_PASSWORD to your actual MySQL root password
# ============================================================
MYSQL_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "user":     "root",
    "password": "8302267897",        # ← CHANGE THIS to your MySQL password
    "charset":  "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

# ============================================================
#  MONGODB CONFIG
#  Default local MongoDB — no changes needed if running locally
# ============================================================
MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB  = "swiftbite"

# ============================================================
#  NODE A — Transactions (customers, orders, payments)
# ============================================================
def get_node_a():
    conn = pymysql.connect(**MYSQL_CONFIG, database="swiftbite_node_a")
    return conn

# ============================================================
#  NODE B — Catalog (restaurants, menu, reviews)
# ============================================================
def get_node_b():
    conn = pymysql.connect(**MYSQL_CONFIG, database="swiftbite_node_b")
    return conn

# ============================================================
#  NODE C — Delivery (agents, tracking)
# ============================================================
def get_node_c():
    conn = pymysql.connect(**MYSQL_CONFIG, database="swiftbite_node_c")
    return conn

# ============================================================
#  MONGODB — Notifications, Tracking, Carts
# ============================================================
def get_mongo():
    client = pymongo.MongoClient(MONGO_URI)
    db     = client[MONGO_DB]
    return db

# ============================================================
#  TEST ALL CONNECTIONS
#  Run this file directly to verify: python db.py
# ============================================================
if __name__ == "__main__":
    print("\n🔍 Testing all database connections...\n")

    # Test Node A
    try:
        conn = get_node_a()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM customers")
            result = cur.fetchone()
        conn.close()
        print(f"  ✅ Node A (swiftbite_node_a) — Connected! Customers: {result['cnt']}")
    except Exception as e:
        print(f"  ❌ Node A FAILED: {e}")

    # Test Node B
    try:
        conn = get_node_b()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM restaurants")
            result = cur.fetchone()
        conn.close()
        print(f"  ✅ Node B (swiftbite_node_b) — Connected! Restaurants: {result['cnt']}")
    except Exception as e:
        print(f"  ❌ Node B FAILED: {e}")

    # Test Node C
    try:
        conn = get_node_c()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM delivery_agents")
            result = cur.fetchone()
        conn.close()
        print(f"  ✅ Node C (swiftbite_node_c) — Connected! Agents: {result['cnt']}")
    except Exception as e:
        print(f"  ❌ Node C FAILED: {e}")

    # Test MongoDB
    try:
        db = get_mongo()
        collections = db.list_collection_names()
        print(f"  ✅ MongoDB (swiftbite) — Connected! Collections: {collections if collections else 'empty (will add in Step 14)'}")
    except Exception as e:
        print(f"  ⚠️  MongoDB: {e} — Start MongoDB service and retry")

    print("\n✅ Connection test complete!\n")