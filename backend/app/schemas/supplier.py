from pydantic import BaseModel, ConfigDict


class SupplierOut(BaseModel):
    id: int
    name: str
    industry: str
    location: str
    rating: float
    minimum_order_quantity: int
    average_delivery_days: int
    bulk_discount_percent: float

    model_config = ConfigDict(from_attributes=True)


class SupplierListResponse(BaseModel):
    items: list[SupplierOut]
    total: int
