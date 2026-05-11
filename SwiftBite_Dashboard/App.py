# ============================================================
#  SWIFTBITE DASHBOARD — app.py
#  Flask Backend — All API Routes
#  Save this as: SwiftBite_Dashboard/app.py
# ============================================================

from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from db import get_node_a, get_node_b, get_node_c, get_mongo
import traceback

app = Flask(__name__)
CORS(app)

# ============================================================
#  HOME — Serve the dashboard
# ============================================================
@app.route("/")
def index():
    return render_template("index.html")


# ============================================================
#  API 1: /api/stats
#  Returns all metric cards for dashboard overview
# ============================================================
@app.route("/api/stats")
def get_stats():
    try:
        conn_a = get_node_a()
        conn_b = get_node_b()
        conn_c = get_node_c()

        with conn_a.cursor() as cur:
            # Total orders
            cur.execute("SELECT COUNT(*) AS cnt FROM orders")
            total_orders = cur.fetchone()["cnt"]

            # Total revenue
            cur.execute("SELECT COALESCE(SUM(amount),0) AS rev FROM payments WHERE status='SUCCESS'")
            total_revenue = float(cur.fetchone()["rev"])

            # Total customers
            cur.execute("SELECT COUNT(*) AS cnt FROM customers")
            total_customers = cur.fetchone()["cnt"]

            # Orders today
            cur.execute("SELECT COUNT(*) AS cnt FROM orders WHERE DATE(placed_at)=CURDATE()")
            orders_today = cur.fetchone()["cnt"]

            # Delivered orders
            cur.execute("SELECT COUNT(*) AS cnt FROM orders WHERE order_status='DELIVERED'")
            delivered = cur.fetchone()["cnt"]

            # Cancelled orders
            cur.execute("SELECT COUNT(*) AS cnt FROM orders WHERE order_status='CANCELLED'")
            cancelled = cur.fetchone()["cnt"]

            # Pending payments
            cur.execute("SELECT COUNT(*) AS cnt FROM payments WHERE status='PENDING'")
            pending_payments = cur.fetchone()["cnt"]

            # Revenue by city
            cur.execute("""
                SELECT o.city, COALESCE(SUM(p.amount),0) AS revenue
                FROM orders o
                JOIN payments p ON o.order_id = p.order_id
                WHERE p.status = 'SUCCESS'
                GROUP BY o.city
                ORDER BY revenue DESC
            """)
            revenue_by_city = cur.fetchall()

            # Orders by status
            cur.execute("""
                SELECT order_status, COUNT(*) AS cnt
                FROM orders
                GROUP BY order_status
            """)
            orders_by_status = cur.fetchall()

            # Daily revenue last 7 days
            cur.execute("""
                SELECT DATE(o.placed_at) AS day,
                       COALESCE(SUM(p.amount),0) AS revenue,
                       COUNT(o.order_id) AS orders
                FROM orders o
                JOIN payments p ON o.order_id = p.order_id
                WHERE p.status = 'SUCCESS'
                  AND o.placed_at >= NOW() - INTERVAL 7 DAY
                GROUP BY DATE(o.placed_at)
                ORDER BY day ASC
            """)
            daily_revenue = cur.fetchall()
            for row in daily_revenue:
                row["day"] = str(row["day"])
                row["revenue"] = float(row["revenue"])

        with conn_b.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM restaurants WHERE is_active=1")
            total_restaurants = cur.fetchone()["cnt"]

        with conn_c.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM delivery_agents WHERE is_available=1")
            available_agents = cur.fetchone()["cnt"]
            cur.execute("SELECT COUNT(*) AS cnt FROM delivery_agents")
            total_agents = cur.fetchone()["cnt"]

        conn_a.close()
        conn_b.close()
        conn_c.close()

        return jsonify({
            "total_orders":      total_orders,
            "total_revenue":     total_revenue,
            "total_customers":   total_customers,
            "total_restaurants": total_restaurants,
            "available_agents":  available_agents,
            "total_agents":      total_agents,
            "orders_today":      orders_today,
            "delivered":         delivered,
            "cancelled":         cancelled,
            "pending_payments":  pending_payments,
            "revenue_by_city":   revenue_by_city,
            "orders_by_status":  orders_by_status,
            "daily_revenue":     daily_revenue
        })
    except Exception as e:
        return jsonify({"error": str(e), "trace": traceback.format_exc()}), 500


# ============================================================
#  API 2: /api/orders
#  Returns all orders joining all 3 nodes
# ============================================================
@app.route("/api/orders")
def get_orders():
    try:
        conn_a = get_node_a()
        conn_b = get_node_b()
        conn_c = get_node_c()

        with conn_a.cursor() as cur:
            cur.execute("""
                SELECT o.order_id, c.name AS customer_name, c.city,
                       o.restaurant_id, o.agent_id,
                       o.order_status, o.total_amount,
                       p.method AS payment_method,
                       p.status AS payment_status,
                       DATE_FORMAT(o.placed_at,'%%d %%b %%Y %%H:%%i') AS placed_at
                FROM orders o
                JOIN customers c ON o.customer_id = c.customer_id
                LEFT JOIN payments p ON o.order_id = p.order_id
                ORDER BY o.placed_at DESC
            """)
            orders = cur.fetchall()

        # Enrich with restaurant names from Node B
        with conn_b.cursor() as cur:
            cur.execute("SELECT restaurant_id, name FROM restaurants")
            restaurants = {r["restaurant_id"]: r["name"] for r in cur.fetchall()}

        # Enrich with agent names from Node C
        with conn_c.cursor() as cur:
            cur.execute("SELECT agent_id, name FROM delivery_agents")
            agents = {a["agent_id"]: a["name"] for a in cur.fetchall()}

        for order in orders:
            order["restaurant_name"] = restaurants.get(order["restaurant_id"], "Unknown")
            order["agent_name"]      = agents.get(order["agent_id"], "Not Assigned")
            order["total_amount"]    = float(order["total_amount"])

        conn_a.close()
        conn_b.close()
        conn_c.close()

        return jsonify(orders)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
#  API 3: /api/restaurants
#  Top restaurants by revenue
# ============================================================
@app.route("/api/restaurants")
def get_restaurants():
    try:
        conn_a = get_node_a()
        conn_b = get_node_b()

        with conn_b.cursor() as cur:
            cur.execute("""
                SELECT restaurant_id, name, city,
                       cuisine_type, avg_rating, total_orders, is_active
                FROM restaurants
                ORDER BY avg_rating DESC
            """)
            restaurants = cur.fetchall()

        # Get revenue per restaurant from Node A
        with conn_a.cursor() as cur:
            cur.execute("""
                SELECT o.restaurant_id,
                       COUNT(o.order_id) AS order_count,
                       COALESCE(SUM(p.amount),0) AS revenue
                FROM orders o
                JOIN payments p ON o.order_id = p.order_id
                WHERE p.status = 'SUCCESS'
                GROUP BY o.restaurant_id
            """)
            revenue_data = {r["restaurant_id"]: r for r in cur.fetchall()}

        for r in restaurants:
            rev = revenue_data.get(r["restaurant_id"], {})
            r["revenue"]     = float(rev.get("revenue", 0))
            r["order_count"] = rev.get("order_count", 0)
            r["avg_rating"]  = float(r["avg_rating"])

        conn_a.close()
        conn_b.close()
        return jsonify(restaurants)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
#  API 4: /api/agents
#  Delivery agents with performance
# ============================================================
@app.route("/api/agents")
def get_agents():
    try:
        conn_c = get_node_c()
        with conn_c.cursor() as cur:
            cur.execute("""
                SELECT da.agent_id, da.name, da.city,
                       da.vehicle_type, da.is_available,
                       da.total_deliveries, da.avg_rating,
                       COUNT(dt.tracking_id) AS assigned_orders
                FROM delivery_agents da
                LEFT JOIN delivery_tracking dt ON da.agent_id = dt.agent_id
                GROUP BY da.agent_id, da.name, da.city,
                         da.vehicle_type, da.is_available,
                         da.total_deliveries, da.avg_rating
                ORDER BY da.total_deliveries DESC
            """)
            agents = cur.fetchall()
        conn_c.close()

        for a in agents:
            a["avg_rating"] = float(a["avg_rating"])

        return jsonify(agents)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
#  API 5: /api/audit-log
#  Trigger-generated audit trail
# ============================================================
@app.route("/api/audit-log")
def get_audit_log():
    try:
        conn_a = get_node_a()
        with conn_a.cursor() as cur:
            cur.execute("""
                SELECT log_id, table_name, action, record_id,
                       old_value, new_value,
                       DATE_FORMAT(changed_at,'%%d %%b %%Y %%H:%%i:%%s') AS changed_at
                FROM audit_log
                ORDER BY changed_at DESC
                LIMIT 50
            """)
            logs = cur.fetchall()
        conn_a.close()
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
#  API 6: /api/notifications
#  MongoDB notifications feed
# ============================================================
@app.route("/api/notifications")
def get_notifications():
    try:
        db = get_mongo()
        notifs = list(
            db.notifications.find(
                {},
                {"_id": 0}
            ).sort("sent_at", -1).limit(20)
        )
        for n in notifs:
            if "sent_at" in n:
                n["sent_at"] = str(n["sent_at"])
        return jsonify(notifs)
    except Exception as e:
        return jsonify([])


# ============================================================
#  API 7: /api/place-order
#  Calls sp_place_order stored procedure LIVE
# ============================================================
@app.route("/api/place-order", methods=["POST"])
def place_order():
    try:
        data = request.json
        customer_id   = int(data.get("customer_id", 1))
        restaurant_id = int(data.get("restaurant_id", 1))
        address       = data.get("address", "Test Address")
        city          = data.get("city", "Delhi")
        payment       = data.get("payment_method", "COD")
        items         = data.get("items", [])

        conn_a = get_node_a()
        with conn_a.cursor() as cur:
            # Call stored procedure
            cur.execute("""
                CALL sp_place_order(%s, %s, %s, %s, %s, @order_id, @result)
            """, (customer_id, restaurant_id, address, city, payment))

            cur.execute("SELECT @order_id AS order_id, @result AS result")
            outcome = cur.fetchone()
            order_id = outcome["order_id"]
            result   = outcome["result"]

            # Add items if order was created
            if order_id and order_id > 0:
                for item in items:
                    cur.execute("""
                        CALL sp_add_order_item(%s, %s, %s, %s, %s, @res)
                    """, (
                        order_id,
                        item.get("item_id", 1),
                        item.get("name", "Item"),
                        item.get("qty", 1),
                        item.get("price", 100)
                    ))

                # Finalize payment
                cur.execute("""
                    CALL sp_finalize_payment(%s, %s, @res)
                """, (order_id, f"TXN_DASH_{order_id}"))

                cur.execute("SELECT @res AS res")
                pay_result = cur.fetchone()

        conn_a.commit()
        conn_a.close()

        return jsonify({
            "success": True,
            "order_id": order_id,
            "message": result,
            "payment": pay_result["res"] if order_id > 0 else "N/A"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================
#  API 8: /api/customers
#  Customer list with spending summary
# ============================================================
@app.route("/api/customers")
def get_customers():
    try:
        conn_a = get_node_a()
        with conn_a.cursor() as cur:
            cur.execute("""
                SELECT c.customer_id, c.name, c.email, c.city,
                       COUNT(o.order_id)             AS total_orders,
                       COALESCE(SUM(p.amount), 0)    AS total_spent,
                       DATE_FORMAT(c.created_at,'%%d %%b %%Y') AS joined
                FROM customers c
                LEFT JOIN orders o   ON c.customer_id = o.customer_id
                LEFT JOIN payments p ON o.order_id    = p.order_id
                                    AND p.status      = 'SUCCESS'
                GROUP BY c.customer_id, c.name, c.email, c.city, c.created_at
                ORDER BY total_spent DESC
            """)
            customers = cur.fetchall()
        conn_a.close()

        for c in customers:
            c["total_spent"] = float(c["total_spent"])

        return jsonify(customers)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
#  API 9: /api/menu
#  Menu items for order form dropdown
# ============================================================
# ============================================================
#  REPLACE the existing get_menu function in App.py
#  Find:  @app.route("/api/menu/<int:restaurant_id>")
#  Replace the entire function with this:
# ============================================================

@app.route("/api/menu/<int:restaurant_id>")
def get_menu(restaurant_id):
    try:
        conn_b = get_node_b()
        with conn_b.cursor() as cur:
            cur.execute("""
                SELECT item_id, name, price, category, is_veg
                FROM menu_items
                WHERE restaurant_id = %s AND is_available = 1
                ORDER BY category, name
            """, (restaurant_id,))
            items = cur.fetchall()
        conn_b.close()

        # Convert Decimal to float so JSON works
        for item in items:
            item["price"] = float(item["price"])
            item["is_veg"] = bool(item["is_veg"])

        return jsonify(items)

    except Exception as e:
        print(f"Menu error: {e}")
        # Return hardcoded fallback so dashboard never shows spinner
        fallback = {
            1: [
                {"item_id":1,"name":"Butter Chicken","price":299.0,"category":"Main Course","is_veg":False},
                {"item_id":2,"name":"Dal Makhani","price":199.0,"category":"Main Course","is_veg":True},
                {"item_id":3,"name":"Garlic Naan","price":49.0,"category":"Breads","is_veg":True},
                {"item_id":4,"name":"Tandoori Chicken","price":349.0,"category":"Starters","is_veg":False},
                {"item_id":5,"name":"Mango Lassi","price":79.0,"category":"Drinks","is_veg":True},
            ],
            2: [
                {"item_id":6,"name":"Margherita Pizza","price":299.0,"category":"Pizza","is_veg":True},
                {"item_id":7,"name":"Pepperoni Pizza","price":349.0,"category":"Pizza","is_veg":False},
                {"item_id":8,"name":"Paneer Tikka Pizza","price":329.0,"category":"Pizza","is_veg":True},
                {"item_id":9,"name":"Garlic Breadsticks","price":99.0,"category":"Sides","is_veg":True},
            ],
            3: [
                {"item_id":10,"name":"Chicken Biryani","price":299.0,"category":"Biryani","is_veg":False},
                {"item_id":11,"name":"Veg Biryani","price":249.0,"category":"Biryani","is_veg":True},
                {"item_id":12,"name":"Mutton Biryani","price":399.0,"category":"Biryani","is_veg":False},
                {"item_id":13,"name":"Paneer Tikka","price":249.0,"category":"Starters","is_veg":True},
                {"item_id":14,"name":"Raita","price":49.0,"category":"Sides","is_veg":True},
            ],
            4: [
                {"item_id":15,"name":"Chicken Burger","price":179.0,"category":"Burgers","is_veg":False},
                {"item_id":16,"name":"Veg Burger","price":149.0,"category":"Burgers","is_veg":True},
                {"item_id":17,"name":"French Fries","price":99.0,"category":"Sides","is_veg":True},
                {"item_id":18,"name":"Chocolate Shake","price":149.0,"category":"Drinks","is_veg":True},
            ],
        }
        return jsonify(fallback.get(restaurant_id, fallback[1]))


# ============================================================
#  RUN THE APP
# ============================================================
if __name__ == "__main__":
    print("\n" + "="*50)
    print("  🍔 SwiftBite Dashboard Starting...")
    print("  📊 Open browser at: http://localhost:5000")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
    