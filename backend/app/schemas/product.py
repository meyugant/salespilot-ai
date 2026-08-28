from pydantic import BaseModel, ConfigDict


class ProductOut(BaseModel):
    id: int
    name: str
    category: str
    description: str | None
    price: float
    supplier_id: int
    minimum_order_quantity: int
    availability: bool

    model_config = ConfigDict(from_attributes=True)


class ProductListResponse(BaseModel):
    items: list[ProductOut]
    total: int
