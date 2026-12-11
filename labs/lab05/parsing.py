from bs4 import BeautifulSoup, Tag


class PageStructureError(ValueError):
    """Помилка структури вхідної HTML-сторінки."""


def _extract_text(card: Tag, selector: str) -> str:
    element = card.select_one(selector)
    if element is None:
        return ""
    return element.get_text(" ", strip=True)


def _extract_attr(card: Tag, selector: str, attr: str) -> str:
    element = card.select_one(selector)
    if element is None:
        return ""
    value = element.get(attr)
    if not isinstance(value, str):
        return ""
    return value.strip()


def parse_page(html: str, source_file: str) -> list[dict[str, str | int]]:
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one("main#measurements")
    if container is None:
        raise PageStructureError(
            f"У файлі '{source_file}' відсутній контейнер 'main#measurements'."
        )

    cards = container.select("article.measurement")
    if not cards:
        raise PageStructureError(
            f"У файлі '{source_file}' не знайдено жодної картки 'article.measurement'."
        )

    records: list[dict[str, str | int]] = []
    for index, card in enumerate(cards, start=1):
        raw_id = card.get("data-id")
        record_id = raw_id.strip() if isinstance(raw_id, str) else ""

        records.append(
            {
                "source_file": source_file,
                "card_index": index,
                "record_id": record_id,
                "observed_at": _extract_attr(card, "time", "datetime"),
                "group": _extract_text(card, ".group"),
                "x": _extract_text(card, ".x"),
                "y": _extract_text(card, ".y"),
            }
        )

    return records
