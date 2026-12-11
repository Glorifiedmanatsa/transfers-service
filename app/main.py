from decimal import Decimal

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.db import get_conn
from app.fees import calculate_fee

MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("1000")
VALID_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}

app = FastAPI(title="Transfers Service")


class TransferIn(BaseModel):
    customerId: int
    recipientId: int
    amount: Decimal


def to_json(row):
    """Convert a database row to the API's response shape."""
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": row["amount"],
        "fee": row["fee"],
        "total": row["total"],
        "status": row["status"],
        "createdAt": row["created_at"],
    }


@app.exception_handler(RequestValidationError)
async def validation_handler(request, exc):
    # Return 400 (not FastAPI's default 422) with readable messages.
    messages = []
    for err in exc.errors():
        field = ".".join(str(part) for part in err["loc"][1:])
        messages.append(f"{field}: {err['msg']}")
    return JSONResponse(status_code=400, content={"detail": messages})


@app.get("/health")
def health():
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
    except Exception:
        raise HTTPException(status_code=503, detail="database unreachable")
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn):
    if body.amount < MIN_AMOUNT or body.amount > MAX_AMOUNT:
        raise HTTPException(400, "amount must be between 10 and 1000")
    if body.amount.as_tuple().exponent < -2:
        raise HTTPException(400, "amount can have at most 2 decimal places")

    fee = calculate_fee(body.amount)
    total = body.amount + fee

    with get_conn() as conn:
        customer = conn.execute(
            "SELECT 1 FROM customers WHERE id = %s", (body.customerId,)
        ).fetchone()
        if not customer:
            raise HTTPException(400, "customer does not exist")

        recipient = conn.execute(
            "SELECT 1 FROM recipients WHERE id = %s AND customer_id = %s",
            (body.recipientId, body.customerId),
        ).fetchone()
        if not recipient:
            raise HTTPException(
                400, "recipient does not exist or does not belong to this customer"
            )

        row = conn.execute(
            """
            INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
            VALUES (%s, %s, %s, %s, %s, 'PENDING')
            RETURNING *
            """,
            (body.customerId, body.recipientId, body.amount, fee, total),
        ).fetchone()
    return to_json(row)


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "transfer not found")
    return to_json(row)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int):
    with get_conn() as conn:
        # One atomic statement: only a PENDING transfer can change.
        row = conn.execute(
            """
            UPDATE transfers SET status = 'CANCELLED'
            WHERE id = %s AND status = 'PENDING'
            RETURNING *
            """,
            (transfer_id,),
        ).fetchone()
        if row:
            return to_json(row)

        exists = conn.execute(
            "SELECT 1 FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if not exists:
        raise HTTPException(404, "transfer not found")
    raise HTTPException(409, "only PENDING transfers can be cancelled")


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(customer_id: int, status: str | None = None):
    if status is not None and status not in VALID_STATUSES:
        raise HTTPException(
            400, "status must be one of PENDING, PAID, FAILED, CANCELLED"
        )

    with get_conn() as conn:
        customer = conn.execute(
            "SELECT 1 FROM customers WHERE id = %s", (customer_id,)
        ).fetchone()
        if not customer:
            raise HTTPException(404, "customer not found")

        if status:
            rows = conn.execute(
                """
                SELECT * FROM transfers
                WHERE customer_id = %s AND status = %s
                ORDER BY created_at DESC, id DESC
                """,
                (customer_id, status),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM transfers
                WHERE customer_id = %s
                ORDER BY created_at DESC, id DESC
                """,
                (customer_id,),
            ).fetchall()
    return [to_json(r) for r in rows]
