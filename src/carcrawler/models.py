from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass(slots=True)
class ExtractionError:
    index: int
    selector: str
    message: str


@dataclass(slots=True)
class ExtractionResult(Generic[T]):
    items: list[T] = field(default_factory=list)
    errors: list[ExtractionError] = field(default_factory=list)
