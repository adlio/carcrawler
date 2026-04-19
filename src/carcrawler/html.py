from __future__ import annotations

from bs4 import BeautifulSoup, Tag


def parse_html(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def text(node: Tag | None) -> str | None:
    if node is None:
        return None
    value = node.get_text(" ", strip=True)
    return value or None


def attr(node: Tag | None, name: str) -> str | None:
    if node is None:
        return None
    value = node.get(name)
    if isinstance(value, list):
        value = " ".join(str(part) for part in value)
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def first(root: Tag, selector: str) -> Tag | None:
    return root.select_one(selector)


def all_(root: Tag, selector: str) -> list[Tag]:
    return list(root.select(selector))
