from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IngestEvent(BaseModel):
    model_config = ConfigDict(strict=True)
    modality: str                  # "photo" | "voice" | "text"
    from_number: str
    message_id: str
    raw_bytes: bytes | None = None   # for photo/voice
    raw_text: str | None = None     # for text
    cdn_url: str | None = None      # stored only briefly, fetched immediately

class ParsedItem(BaseModel):
    model_config = ConfigDict(strict=True)
    raw_name: str
    qty: float
    unit: str                          # "kg"|"g"|"L"|"ml"|"pcs"|"dozen"|"packet"
    confidence: float                  # 0.0-1.0

class ParsedList(BaseModel):
    model_config = ConfigDict(strict=True)
    items: list[ParsedItem]

class ResolvedItem(BaseModel):
    model_config = ConfigDict(strict=True)
    sku_id: str
    name: str
    brand: str
    size: str
    unit_price_inr: float
    qty: int

class ResolvedCart(BaseModel):
    model_config = ConfigDict(strict=True)
    items: list[ResolvedItem]

    @property
    def total_inr(self) -> float:
        return sum(i.unit_price_inr * i.qty for i in self.items)

class OrderRecord(BaseModel):
    model_config = ConfigDict(strict=True)
    household_id: str
    order_id: str
    amount_inr: float
    items_json: str
    placed_at: datetime
