from pydantic import BaseModel
from typing import Optional


class RefundRequest(BaseModel):
    transaction_id: int
    refund_amount: Optional[float] = None
    reason: Optional[str] = None