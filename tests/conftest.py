from __future__ import annotations

from pathlib import Path


def read_fixture(*parts: str) -> str:
    root = Path(__file__).parent / 'fixtures'
    return (root.joinpath(*parts)).read_text()
