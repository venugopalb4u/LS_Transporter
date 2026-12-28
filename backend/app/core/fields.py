"""Input types shared by the API schemas."""
import re
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, StringConstraints


def _mobile(value: str) -> str:
    digits = re.sub(r"[\s-]", "", str(value))
    digits = re.sub(r"^(\+91|91(?=\d{10}$)|0(?=\d{10}$))", "", digits)
    if not re.fullmatch(r"[6-9][0-9]{9}", digits):
        raise ValueError("Enter a 10 digit mobile number")
    return digits


def _pin(value: str) -> str:
    if not re.fullmatch(r"[0-9]{4,6}", value):
        raise ValueError("PIN must be 4 to 6 digits")
    return value


Mobile = Annotated[str, AfterValidator(_mobile)]
Pin = Annotated[str, AfterValidator(_pin)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Language = Annotated[str, StringConstraints(pattern="^(en|te|hi)$")]
