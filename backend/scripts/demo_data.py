"""Adds made-up customers and delivered orders, then prints a chat link for each."""

import json
import os
import urllib.request
from pathlib import Path

API = os.environ.get("API_URL", "http://localhost:8000") + "/api"


def staff_key() -> str:
    if os.environ.get("STAFF_KEY"):
        return os.environ["STAFF_KEY"]
    env = Path(__file__).resolve().parent.parent / ".env"
    return next(line.split("=", 1)[1].strip() for line in env.read_text().splitlines() if line.startswith("STAFF_KEY="))


def call(method: str, path: str, body: dict | None = None):
    request = urllib.request.Request(
        API + path, data=json.dumps(body).encode() if body else None, method=method,
        headers={"Content-Type": "application/json", "X-Staff-Key": staff_key()},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


existing = {order["order_reference"] for order in call("GET", "/orders?limit=500")}
for number, (name, medicine) in enumerate(
    [("Kumar Perera", "Vitamin D Tablets"), ("Nimali Silva", "Cetirizine"), ("Arjun Raj", "Omeprazole")], 1001
):
    reference = f"DEMO-{number}"
    if reference in existing:
        continue
    customer = call("POST", "/customers", {
        "full_name": name, "phone_number": f"+9477000{number}", "email": f"demo{number}@example.com",
        "language": "English", "country": "Sri Lanka"})
    order = call("POST", "/orders", {
        "order_reference": reference, "customer_id": customer["id"], "total_amount": 1500,
        "items": [{"medicine_name": medicine, "quantity": 1}]})
    call("PATCH", f"/orders/{order['id']}/status", {"delivery_status": "DELIVERED"})
    print(reference, name, call("POST", f"/chat/links/{order['id']}")["url"])
