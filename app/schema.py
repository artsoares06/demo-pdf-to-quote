"""The quote-sheet field catalog and the structured-output schema sent to Claude."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

from pydantic import BaseModel, Field, create_model

Confidence = Literal["high", "medium", "low"]


@dataclass(frozen=True)
class FieldSpec:
    key: str
    label: str
    unit: str  # target unit in the quote sheet ("" when the value is free text)
    hint: str  # what to look for / how to normalise


# Order here = order of rows in the spreadsheet.
FIELDS: tuple[FieldSpec, ...] = (
    FieldSpec("customer_name", "Customer", "", "Company issuing the RFQ/spec."),
    FieldSpec("rfq_reference", "RFQ / document no.", "", "Enquiry, RFQ or specification number, incl. revision if any."),
    FieldSpec("project_name", "Project / site", "", "Project, plant or site the pumps are for."),
    FieldSpec("quote_due_date", "Quote due date", "date", "Deadline to submit the quotation, ISO format YYYY-MM-DD."),
    FieldSpec("quantity", "Quantity", "units", "Number of complete pump units (spares go in the note)."),
    FieldSpec("pumped_fluid", "Pumped fluid", "", "Liquid handled, incl. concentration or solids."),
    FieldSpec("flow_rate", "Rated flow", "m3/h", "Rated/duty flow. Convert US gpm (x 0.2271) or other units to m3/h."),
    FieldSpec("differential_head", "Differential head", "m", "Rated differential / total dynamic head. Convert ft (x 0.3048)."),
    FieldSpec("fluid_temperature", "Pumping temperature", "°C", "Max or rated pumping temperature. Convert °F."),
    FieldSpec("specific_gravity", "Specific gravity", "-", "Specific gravity / relative density at pumping temperature."),
    FieldSpec("npsh_available", "NPSH available", "m", "NPSHa. Convert ft if needed."),
    FieldSpec("pump_type", "Pump type", "", "Pump configuration, e.g. end suction, split case, slurry."),
    FieldSpec("casing_material", "Casing material", "", "Casing material / grade."),
    FieldSpec("impeller_material", "Impeller material", "", "Impeller material / grade."),
    FieldSpec("shaft_seal", "Shaft seal", "", "Seal type and flush/barrier plan."),
    FieldSpec("motor_power", "Motor power", "kW", "Motor rating. Convert hp (x 0.7457)."),
    FieldSpec("power_supply", "Power supply", "", "Voltage / phases / frequency, e.g. 400 V / 3 ph / 50 Hz."),
    FieldSpec("motor_enclosure", "Motor enclosure", "", "IP rating and/or enclosure type (TEFC, ODP...)."),
    FieldSpec("hazardous_area", "Hazardous area", "", "Area classification / Ex marking, or 'non-hazardous'."),
    FieldSpec("performance_test", "Performance test", "", "Test requirement (witnessed or not, standard, grade)."),
    FieldSpec("delivery_time", "Delivery time", "weeks", "Lead time the customer requires, in weeks if possible."),
    FieldSpec("warranty", "Warranty", "months", "Warranty period and its start event."),
)

FIELD_BY_KEY = {f.key: f for f in FIELDS}


class FieldResult(BaseModel):
    """One extracted value with its evidence."""

    value: Optional[str] = Field(
        description="Normalised value in the target unit (number only when a unit is given), or null if the document does not state it."
    )
    page: Optional[int] = Field(description="1-based page number where the evidence is, or null.")
    quote: Optional[str] = Field(
        description="Short verbatim excerpt copied character-for-character from that page that supports the value, or null."
    )
    confidence: Confidence = Field(description="high = stated explicitly; medium = converted or interpreted; low = guessed or absent.")
    note: Optional[str] = Field(description="Conversions, assumptions, superseded values or anything a reviewer should check.")


# One property per catalog field -> the model must answer every field, nothing more.
QuoteExtraction = create_model(  # type: ignore[call-overload]
    "QuoteExtraction",
    __base__=BaseModel,
    **{f.key: (FieldResult, ...) for f in FIELDS},
    warnings=(list[str], Field(description="Document-level issues: conflicts, revisions, ambiguities.")),
)
