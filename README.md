# Laundry Service Management System

A desktop application built with Python and PyQt6 for managing laundry shop orders. It supports full CRUD operations on orders with live price estimation, backed by SQLite for persistent storage.

## Features

- **Create, view, update, and delete orders** through a PyQt6 GUI
- **Live price preview** that updates as you change the service type or weight
- **Three service types** with polymorphic pricing:
  - Wash and Fold: ₱65/kg
  - Dry Cleaning: ₱65/kg + ₱50 handling fee
  - Ironing: ₱50/kg
- **Order status tracking:** Pending → In Progress → Ready → Completed
- **Input validation** for customer name, weight, and status
- **SQLite persistence** with constraint checks at the database level

## OOP Concepts Applied

- **Abstraction:** `LaundryService` abstract base class
- **Inheritance and polymorphism:** `WashAndFold`, `DryCleaning`, and `Ironing` each implement `calculate_price()`
- **Encapsulation:** private attributes and validated property setters in `LaundryOrder`
- **Factory pattern:** `ServiceFactory` creates the correct service from its name

## Project Structure

```
├── main.py            # PyQt6 GUI
├── models.py          # LaundryService classes, ServiceFactory, LaundryOrder
├── database.py        # DatabaseManager (SQLite CRUD)
└── test_backend.py    # Backend test script (no GUI)
```

## Requirements

- Python 3.10+
- PyQt6

## Installation and Usage

```bash
git clone https://github.com/your-username/laundry-service-management.git
cd laundry-service-management
pip install PyQt6
python main.py
```

To test the backend without the GUI:

```bash
python test_backend.py
```

The database file `laundry_service.db` is created automatically on first run.

## Team

- Add your members here

## License

MIT
