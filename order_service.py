import argparse
import logging
import os
import threading
import time

import jwt
from flask import Flask, Response, g, jsonify, request

HOST = "127.0.0.1"
PORT = 5000
# Note: static HS256 secret for lab simulation; production services load secrets from KMS/environment.
JWT_SECRET = "lect11-rest-order-service-secret-key-32b"
JWT_ALG = "HS256"
JWT_TTL = 3600
SPEC_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "openapi.yaml")

app = Flask(__name__)
logging.getLogger("werkzeug").setLevel(logging.ERROR)

# Note: in-memory order store for lab simulation; production services use a persistent database.
store_lock = threading.Lock()
orders: dict[int, dict] = {}
next_id = 101


def build_links(order_id: int, status: str) -> dict[str, dict[str, str]]:
    base = f"/api/v1/orders/{order_id}"
    links = {"self": {"href": base, "method": "GET"}}
    if status == "PENDING":
        links["update"] = {"href": base, "method": "PUT"}
        links["delete"] = {"href": base, "method": "DELETE"}
        links["pay"] = {"href": f"{base}/pay", "method": "POST"}
        links["cancel"] = {"href": f"{base}/cancel", "method": "POST"}
    elif status == "PAID":
        links["ship"] = {"href": f"{base}/ship", "method": "POST"}
    elif status == "CANCELLED":
        links["delete"] = {"href": base, "method": "DELETE"}
    return links


def serialize_order(order: dict) -> dict:
    return {**order, "_links": build_links(order["id"], order["status"])}


def validate_order_input(body) -> tuple[str, int, float]:
    if not isinstance(body, dict):
        raise ValueError("JSON object body required")
    item = body.get("item")
    quantity = body.get("quantity")
    total = body.get("total")
    if not isinstance(item, str) or not item.strip():
        raise ValueError("'item' must be a non-empty string")
    if type(quantity) is not int or quantity < 1:
        raise ValueError("'quantity' must be an integer >= 1")
    if type(total) not in (int, float) or total <= 0:
        raise ValueError("'total' must be a number > 0")
    return item.strip(), quantity, float(total)


@app.before_request
def jwt_auth_filter():
    if not request.path.startswith("/api/v1/orders"):
        return None
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        print(f"[HTTP {request.method} {request.path}] -> 401 Unauthorized | Missing Bearer token.", flush=True)
        return jsonify({"error": "UNAUTHORIZED", "detail": "Missing Bearer JWT token"}), 401
    token = auth[7:].strip()
    try:
        g.claims = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
    except jwt.InvalidTokenError as exc:
        print(f"[HTTP {request.method} {request.path}] -> 401 Unauthorized | Invalid JWT ({exc}).", flush=True)
        return jsonify({"error": "UNAUTHORIZED", "detail": f"Invalid JWT: {exc}"}), 401
    return None


@app.get("/openapi.yaml")
def get_openapi_spec():
    with open(SPEC_PATH, "r", encoding="utf-8") as fh:
        return Response(fh.read(), mimetype="application/yaml")


@app.post("/api/v1/auth/token")
def issue_token():
    body = request.get_json(silent=True) or {}
    username = body.get("username")
    role = body.get("role", "customer")
    if not isinstance(username, str) or not username.strip():
        return jsonify({"error": "BAD_REQUEST", "detail": "'username' is required"}), 400
    now = int(time.time())
    token = jwt.encode(
        {"sub": username.strip(), "role": str(role), "iat": now, "exp": now + JWT_TTL},
        JWT_SECRET,
        algorithm=JWT_ALG,
    )
    print(f"[HTTP POST /api/v1/auth/token] -> 200 OK | JWT Issued for '{username.strip()}'.", flush=True)
    return jsonify({"access_token": token, "token_type": "Bearer", "expires_in": JWT_TTL}), 200


@app.get("/api/v1/orders")
def list_orders():
    with store_lock:
        result = [serialize_order(o) for o in orders.values()]
    print(f"[HTTP GET /api/v1/orders] -> 200 OK | Returned {len(result)} orders with HATEOAS _links.", flush=True)
    return jsonify({"orders": result}), 200


@app.post("/api/v1/orders")
def create_order():
    global next_id
    try:
        item, quantity, total = validate_order_input(request.get_json(silent=True))
    except ValueError as exc:
        print(f"[HTTP POST /api/v1/orders] -> 400 Bad Request | {exc}.", flush=True)
        return jsonify({"error": "BAD_REQUEST", "detail": str(exc)}), 400
    with store_lock:
        oid = next_id
        next_id += 1
        order = {
            "id": oid,
            "item": item,
            "quantity": quantity,
            "total": total,
            "status": "PENDING",
            "owner": g.claims["sub"],
        }
        orders[oid] = order
    print(f"[HTTP POST /api/v1/orders] -> 201 Created | Order {oid} created (PENDING).", flush=True)
    resp = jsonify(serialize_order(order))
    resp.status_code = 201
    resp.headers["Location"] = f"/api/v1/orders/{oid}"
    return resp


@app.get("/api/v1/orders/<int:order_id>")
def get_order(order_id: int):
    with store_lock:
        order = orders.get(order_id)
    if not order:
        print(f"[HTTP GET /api/v1/orders/{order_id}] -> 404 Not Found.", flush=True)
        return jsonify({"error": "NOT_FOUND", "detail": f"Order {order_id} not found"}), 404
    print(f"[HTTP GET /api/v1/orders/{order_id}] -> 200 OK | Payload + HATEOAS _links returned.", flush=True)
    return jsonify(serialize_order(order)), 200


@app.put("/api/v1/orders/<int:order_id>")
def update_order(order_id: int):
    try:
        item, quantity, total = validate_order_input(request.get_json(silent=True))
    except ValueError as exc:
        print(f"[HTTP PUT /api/v1/orders/{order_id}] -> 400 Bad Request | {exc}.", flush=True)
        return jsonify({"error": "BAD_REQUEST", "detail": str(exc)}), 400
    with store_lock:
        order = orders.get(order_id)
        if not order:
            print(f"[HTTP PUT /api/v1/orders/{order_id}] -> 404 Not Found.", flush=True)
            return jsonify({"error": "NOT_FOUND", "detail": f"Order {order_id} not found"}), 404
        if order["status"] != "PENDING":
            print(f"[HTTP PUT /api/v1/orders/{order_id}] -> 409 Conflict | Cannot modify {order['status']} order.", flush=True)
            return jsonify({"error": "CONFLICT", "detail": f"Cannot update order in {order['status']} state"}), 409
        order["item"], order["quantity"], order["total"] = item, quantity, total
    print(f"[HTTP PUT /api/v1/orders/{order_id}] -> 200 OK | Order updated.", flush=True)
    return jsonify(serialize_order(order)), 200


@app.delete("/api/v1/orders/<int:order_id>")
def delete_order(order_id: int):
    with store_lock:
        order = orders.get(order_id)
        if not order:
            print(f"[HTTP DELETE /api/v1/orders/{order_id}] -> 404 Not Found.", flush=True)
            return jsonify({"error": "NOT_FOUND", "detail": f"Order {order_id} not found"}), 404
        if order["status"] in ("PAID", "SHIPPED"):
            print(f"[HTTP DELETE /api/v1/orders/{order_id}] -> 409 Conflict | Cannot delete {order['status'].lower()} order.", flush=True)
            return jsonify({"error": "CONFLICT", "detail": f"Cannot delete {order['status'].lower()} order"}), 409
        del orders[order_id]
    print(f"[HTTP DELETE /api/v1/orders/{order_id}] -> 200 OK | Order deleted.", flush=True)
    return jsonify({"deleted": order_id}), 200


def _transition(order_id: int, expected: str, target: str, action: str):
    with store_lock:
        order = orders.get(order_id)
        if not order:
            print(f"[HTTP POST /api/v1/orders/{order_id}/{action}] -> 404 Not Found.", flush=True)
            return jsonify({"error": "NOT_FOUND", "detail": f"Order {order_id} not found"}), 404
        if order["status"] != expected:
            print(
                f"[HTTP POST /api/v1/orders/{order_id}/{action}] -> 409 Conflict | "
                f"Cannot {action} order in {order['status']} state.",
                flush=True,
            )
            return jsonify({"error": "CONFLICT", "detail": f"Order must be {expected} to {action}"}), 409
        order["status"] = target
    print(f"[HTTP POST /api/v1/orders/{order_id}/{action}] -> JWT Validated | State Updated to {target}.", flush=True)
    return jsonify(serialize_order(order)), 200


@app.post("/api/v1/orders/<int:order_id>/pay")
def pay_order(order_id: int):
    return _transition(order_id, "PENDING", "PAID", "pay")


@app.post("/api/v1/orders/<int:order_id>/cancel")
def cancel_order(order_id: int):
    return _transition(order_id, "PENDING", "CANCELLED", "cancel")


@app.post("/api/v1/orders/<int:order_id>/ship")
def ship_order(order_id: int):
    return _transition(order_id, "PAID", "SHIPPED", "ship")


def main():
    parser = argparse.ArgumentParser(description="Lect 11: RESTful Order Management Service & OpenAPI Simulator")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    print(f"[ORDER_SERVICE] Listening on http://{HOST}:{args.port} (OpenAPI: /openapi.yaml)", flush=True)
    app.run(host=HOST, port=args.port, threaded=True)


if __name__ == "__main__":
    main()
