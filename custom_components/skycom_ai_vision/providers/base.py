"""Provider interface."""
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class Reply:
    data: dict | None
    usage: tuple[int,int] | None
    error: str | None = None

class Provider(Protocol):
    async def analyze(self, images: list[bytes], cats: dict, config: dict) -> Reply: ...
