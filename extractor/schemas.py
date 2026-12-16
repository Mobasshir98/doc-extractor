"""What the model has to return. Structured outputs hold it to these shapes, so a field is
either filled or null, never missing or misspelt."""

from typing import Literal

from pydantic import BaseModel, Field


class Party(BaseModel):
    name: str | None
    address: str | None
    gstin: str | None = Field(description="GST number as printed, 15 characters")


class LineItem(BaseModel):
    description: str
    hsn_sac: str | None
    quantity: float | None
    unit_price: float | None
    amount: float | None = Field(description="the line amount as printed, before tax")


class TaxLine(BaseModel):
    name: str = Field(description="CGST, SGST, IGST, UTGST, VAT or cess, as printed")
    rate_percent: float | None
    amount: float | None


class Invoice(BaseModel):
    invoice_number: str | None
    invoice_date: str | None = Field(description="YYYY-MM-DD")
    due_date: str | None = Field(description="YYYY-MM-DD")
    currency: str | None = Field(description="ISO code, INR for rupees")
    place_of_supply: str | None
    supplier: Party
    buyer: Party
    line_items: list[LineItem]
    subtotal: float | None = Field(description="taxable value before tax")
    taxes: list[TaxLine]
    total: float | None
    amount_in_words: str | None


class InsuredMember(BaseModel):
    name: str
    relationship: str | None
    gender: str | None
    date_of_birth: str | None = Field(description="YYYY-MM-DD")
    age: int | None


class Benefit(BaseModel):
    name: str
    limit: str | None


class Policy(BaseModel):
    insurer: str | None
    policy_number: str | None
    product: str | None = Field(description="plan or product name")
    policy_type: str | None = Field(description="for example family floater health, motor, travel")
    policy_holder: str | None
    start_date: str | None = Field(description="YYYY-MM-DD")
    end_date: str | None = Field(description="YYYY-MM-DD")
    sum_insured: float | None
    net_premium: float | None
    tax_amount: float | None
    total_premium: float | None
    nominee: str | None
    members: list[InsuredMember]
    benefits: list[Benefit]


class Extraction(BaseModel):
    document_type: Literal["invoice", "insurance_policy", "other"]
    summary: str = Field(description="one short sentence on what the document is")
    invoice: Invoice | None
    policy: Policy | None


class CensusColumns(BaseModel):
    """Column letter of each field, null when the sheet has no such column."""

    employee_id: str | None
    employee_name: str | None
    member_name: str | None
    relationship: str | None
    date_of_birth: str | None
    gender: str | None
    sum_insured: str | None


class CensusMapping(BaseModel):
    sheet: str
    header_row: int
    columns: CensusColumns
    date_order: Literal["DMY", "MDY", "YMD"]
