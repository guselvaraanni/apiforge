"""ShopEasy sample data. It resets when the server restarts."""

products = [
    {"id": 1, "name": "Wireless Mouse", "price": 799, "stock": 40},
    {"id": 2, "name": "Mechanical Keyboard", "price": 3499, "stock": 15},
    {"id": 3, "name": "USB-C Hub", "price": 1999, "stock": 25},
]

customers = [
    {"id": 1, "name": "Priya Sharma", "email": "priya.sharma@example.com"},
    {"id": 2, "name": "Arjun Mehta", "email": "arjun.mehta@example.com"},
    {"id": 3, "name": "Sara Khan", "email": "sara.khan@example.com"},
]

# Each order holds one product. Status is placed, shipped or cancelled.
orders = [
    {"id": 1, "customer_id": 1, "product_id": 1, "quantity": 2, "total": 1598, "status": "placed"},
    {"id": 2, "customer_id": 2, "product_id": 2, "quantity": 1, "total": 3499, "status": "shipped"},
    {"id": 3, "customer_id": 3, "product_id": 3, "quantity": 1, "total": 1999, "status": "placed"},
]
