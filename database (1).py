import sqlite3
from models import LaundryOrder


class DatabaseManager:
    """Handles SQLite persistence and CRUD operations for LaundryOrder objects."""

    def __init__(self, db_path: str = "laundry_service.db"):
        self.__db_path = db_path
        self._initialize_database()

    def _get_connection(self) -> sqlite3.Connection:
        """Create a connection with foreign keys and dictionary-like row access."""
        conn = sqlite3.connect(self.__db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _initialize_database(self) -> None:
        """Create the orders table if it does not already exist."""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL CHECK(length(trim(customer_name)) > 0),
            service_type TEXT NOT NULL,
            weight_kg REAL NOT NULL CHECK(weight_kg > 0),
            status TEXT NOT NULL DEFAULT 'Pending',
            total_price REAL NOT NULL CHECK(total_price >= 0),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        conn = self._get_connection()
        try:
            with conn:
                conn.execute(create_table_sql)
        except sqlite3.Error as e:
            conn.rollback()
            raise RuntimeError(f"Database initialization failed: {e}")
        finally:
            conn.close()

    # CREATE
    def create_order(self, order: LaundryOrder) -> int:
        """Insert a new LaundryOrder into SQLite and return its generated ID."""
        sql = """
        INSERT INTO orders (customer_name, service_type, weight_kg, status, total_price)
        VALUES (?, ?, ?, ?, ?);
        """
        params = (
            order.customer_name,
            order.service_type,
            order.weight_kg,
            order.status,
            order.total_price,
        )
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to create order: {e}")
        finally:
            conn.close()

    # READ (All)
    def get_all_orders(self) -> list[LaundryOrder]:
        """Retrieve all orders ordered by newest first."""
        sql = "SELECT order_id, customer_name, service_type, weight_kg, status, total_price FROM orders ORDER BY order_id DESC;"
        conn = self._get_connection()
        try:
            rows = conn.execute(sql).fetchall()
            return [
                LaundryOrder(
                    order_id=row["order_id"],
                    customer_name=row["customer_name"],
                    service_type=row["service_type"],
                    weight_kg=row["weight_kg"],
                    status=row["status"],
                    total_price=row["total_price"],
                )
                for row in rows
            ]
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to retrieve orders: {e}")
        finally:
            conn.close()

    # READ (Single)
    def get_order_by_id(self, order_id: int) -> LaundryOrder | None:
        """Retrieve a single order by its primary key."""
        sql = "SELECT order_id, customer_name, service_type, weight_kg, status, total_price FROM orders WHERE order_id = ?;"
        conn = self._get_connection()
        try:
            row = conn.execute(sql, (order_id,)).fetchone()
            if not row:
                return None
            return LaundryOrder(
                order_id=row["order_id"],
                customer_name=row["customer_name"],
                service_type=row["service_type"],
                weight_kg=row["weight_kg"],
                status=row["status"],
                total_price=row["total_price"],
            )
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to fetch order #{order_id}: {e}")
        finally:
            conn.close()

    # READ (Aggregate Total Sales)
    def get_total_sales(self, completed_only: bool = True) -> float:
        """Calculate total sales revenue (defaults to Completed orders only)."""
        if completed_only:
            sql = "SELECT COALESCE(SUM(total_price), 0.0) AS total_sales FROM orders WHERE status = 'Completed';"
        else:
            sql = "SELECT COALESCE(SUM(total_price), 0.0) AS total_sales FROM orders;"

        conn = self._get_connection()
        try:
            row = conn.execute(sql).fetchone()
            return round(float(row["total_sales"]), 2)
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to calculate total sales: {e}")
        finally:
            conn.close()

    # UPDATE
    def update_order(self, order: LaundryOrder) -> bool:
        """Update an existing order's status, weight, and recalculated total price."""
        if order.order_id is None:
            raise ValueError("Cannot update an order without an order_id.")

        sql = """
        UPDATE orders
        SET customer_name = ?,
            service_type = ?,
            weight_kg = ?,
            status = ?,
            total_price = ?
        WHERE order_id = ?;
        """
        params = (
            order.customer_name,
            order.service_type,
            order.weight_kg,
            order.status,
            order.total_price,
            order.order_id,
        )
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to update order #{order.order_id}: {e}")
        finally:
            conn.close()

    # DELETE
    def delete_order(self, order_id: int) -> bool:
        """Delete an order record by ID."""
        sql = "DELETE FROM orders WHERE order_id = ?;"
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, (order_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to delete order #{order_id}: {e}")
        finally:
            conn.close()