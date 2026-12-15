"""BOM revision diff and procurement analytics endpoints."""

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from robo_market_service.bom_diff import BomDiffReport, BomLine, diff_bom_revisions

router = APIRouter(tags=["BOM & Analytics"])


class BomLineInput(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    quantity: int = Field(default=1, ge=1, le=100_000, strict=True)
    mpn: Optional[str] = Field(default=None, max_length=120)
    manufacturer: Optional[str] = Field(default=None, max_length=120)
    package: Optional[str] = Field(default=None, max_length=60)
    reference: Optional[str] = Field(default=None, max_length=60)
    preferred_store: Optional[str] = Field(default=None, max_length=60)
    unit_price: Optional[float] = Field(default=None, gt=0, allow_inf_nan=False)

    def to_line(self) -> BomLine:
        return BomLine(
            name=self.name,
            quantity=self.quantity,
            mpn=self.mpn,
            manufacturer=self.manufacturer,
            package=self.package,
            reference=self.reference,
            preferred_store=self.preferred_store,
            unit_price=self.unit_price,
        )


class BomDiffRequest(BaseModel):
    base_version: str = Field(default="v1", min_length=1, max_length=64)
    target_version: str = Field(default="v2", min_length=1, max_length=64)
    base_lines: list[BomLineInput] = Field(default_factory=list, max_length=500)
    target_lines: list[BomLineInput] = Field(default_factory=list, max_length=500)


@router.post("/bom/diff", response_model=BomDiffReport, summary="Compare two BOM revisions")
def compare_bom_revisions(payload: BomDiffRequest) -> BomDiffReport:
    return diff_bom_revisions(
        [line.to_line() for line in payload.base_lines],
        [line.to_line() for line in payload.target_lines],
        base_version=payload.base_version,
        target_version=payload.target_version,
    )
