"""
In-memory shop data for the learning demo.

This is a tiny fake database. Specialist agents read and update these
records through Python functions (tools). There is no real payment,
shipping, or inventory system.
"""

from copy import deepcopy
from datetime import date, timedelta


# Catalog the Product Agent can search.
PRODUCTS = {
    "P101": {
        "id": "P101",
        "name": "Wireless Headphones",
        "category": "audio",
        "price": 79.99,
        "stock": 12,
        "description": "Over-ear Bluetooth headphones with noise cancelling.",
    },
    "P102": {
        "id": "P102",
        "name": "USB-C Cable",
        "category": "accessories",
        "price": 12.99,
        "stock": 50,
        "description": "1 meter USB-C charging cable.",
    },
    "P103": {
        "id": "P103",
        "name": "Laptop Stand",
        "category": "accessories",
        "price": 34.50,
        "stock": 0,
        "description": "Aluminum laptop stand. Currently out of stock.",
        "restock_eta": str(date.today() + timedelta(days=10)),
    },
    "P104": {
        "id": "P104",
        "name": "Mechanical Keyboard",
        "category": "accessories",
        "price": 89.00,
        "stock": 8,
        "description": "Compact mechanical keyboard with brown switches.",
    },
    "P105": {
        "id": "P105",
        "name": "Budget Keyboard",
        "category": "accessories",
        "price": 29.00,
        "stock": 20,
        "description": "Simple membrane keyboard for everyday typing.",
    },
}


# Orders the Order Agent can look up. Status values:
# processing, shipped, delivered, cancelled
ORDERS = {
    "ORD-1001": {
        "id": "ORD-1001",
        "customer_id": "C001",
        "customer_name": "Amina Rahman",
        "items": [{"product_id": "P101", "name": "Wireless Headphones", "qty": 1, "price": 79.99}],
        "total": 79.99,
        "status": "delivered",
        "placed_on": str(date.today() - timedelta(days=12)),
        "delivered_on": str(date.today() - timedelta(days=5)),
    },
    "ORD-1002": {
        "id": "ORD-1002",
        "customer_id": "C001",
        "customer_name": "Amina Rahman",
        "items": [{"product_id": "P102", "name": "USB-C Cable", "qty": 2, "price": 12.99}],
        "total": 25.98,
        "status": "shipped",
        "placed_on": str(date.today() - timedelta(days=2)),
        "delivered_on": None,
        "tracking": "TRK-77821",
    },
    "ORD-1003": {
        "id": "ORD-1003",
        "customer_id": "C002",
        "customer_name": "Karim Hossain",
        "items": [{"product_id": "P104", "name": "Mechanical Keyboard", "qty": 1, "price": 89.00}],
        "total": 89.00,
        "status": "processing",
        "placed_on": str(date.today() - timedelta(days=1)),
        "delivered_on": None,
    },
}


# Refund records the Refund Agent can create or inspect.
REFUNDS = {
    "REF-501": {
        "id": "REF-501",
        "order_id": "ORD-1001",
        "reason": "Customer reported a damaged item.",
        "status": "under_review",
        "amount": 79.99,
    }
}

_next_refund_number = 502


def snapshot_products():
    """Return a copy so agents cannot accidentally mutate the catalog by accident."""
    return deepcopy(PRODUCTS)


def snapshot_orders():
    return deepcopy(ORDERS)


def snapshot_refunds():
    return deepcopy(REFUNDS)


def create_refund_record(order_id, reason, amount):
    """Insert a new refund and return it. Used only by the Refund Agent tool."""
    global _next_refund_number
    refund_id = f"REF-{_next_refund_number}"
    _next_refund_number += 1
    record = {
        "id": refund_id,
        "order_id": order_id,
        "reason": reason,
        "status": "approved",
        "amount": amount,
    }
    REFUNDS[refund_id] = record
    return deepcopy(record)


def cancel_order_record(order_id):
    """Mark an order cancelled if it has not shipped yet."""
    order = ORDERS.get(order_id)
    if not order:
        return None
    if order["status"] != "processing":
        return deepcopy(order)
    order["status"] = "cancelled"
    return deepcopy(order)
