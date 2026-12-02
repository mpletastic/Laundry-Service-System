from models import LaundryOrder
from database import DatabaseManager

if __name__ == "__main__":
    db = DatabaseManager("laundry_service.db")

    # 1. Create using polymorphic pricing
    o1 = LaundryOrder("Juan Dela Cruz", "Wash and Fold", 4.0)   # 4 * 65 = 260.00
    o2 = LaundryOrder("Maria Santos", "Dry Cleaning", 2.0)      # (2 * 65) + 50 = 180.00
    id1 = db.create_order(o1)
    id2 = db.create_order(o2)
    print(f"Created orders #{id1} and #{id2}")

    # 2. Read all
    for order in db.get_all_orders():
        print(f"#{order.order_id} | {order.customer_name} | {order.service_type} | {order.weight_kg}kg | {order.status} | ₱{order.total_price}")

    # 3. Update weight (triggers automatic polymorphic price recalculation)
    fetched = db.get_order_by_id(id2)
    if fetched:
        fetched.weight_kg = 3.0  # (3 * 65) + 50 = 245.00
        fetched.status = "Ready"
        db.update_order(fetched)
        print(f"Updated #{id2} new price: ₱{db.get_order_by_id(id2).total_price}")