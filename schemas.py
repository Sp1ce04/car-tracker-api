from datetime import date
from typing import Optional
from pydantic import BaseModel, Field


class CarCreate(BaseModel):
    make: str = Field(..., examples=["Volkswagen"])
    model: str = Field(..., examples=["Golf"])
    year: int = Field(..., ge=1900, le=2030, examples=[2018])
    mileage: int = Field(..., ge=0, examples=[145000])


class FuelCreate(BaseModel):
    liters: float = Field(..., gt=0, examples=[42.5])
    price_per_liter: float = Field(..., gt=0, examples=[56.99])
    mileage: int = Field(..., ge=0, examples=[145500])
    entry_date: str = Field(default_factory=lambda: date.today().isoformat(), examples=["2026-12-06"])


class MaintenanceCreate(BaseModel):
    description: str = Field(..., examples=["Заміна масла та фільтрів"])
    cost: float = Field(..., ge=0, examples=[3800.0])
    mileage: int = Field(..., ge=0, examples=[145000])
    next_due_mileage: Optional[int] = Field(None, ge=0, examples=[155000])
    record_date: str = Field(default_factory=lambda: date.today().isoformat(), examples=["2026-12-06"])