"""Контекст извлечения и проверяемые ссылки на источники параметров."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class SourceRef:
    """Адресуемое происхождение значения: фрагмент условия или ячейка файла."""

    kind: str
    source: str
    excerpt: str = ""
    start_offset: int | None = None
    end_offset: int | None = None
    sheet: str | None = None
    cell: str | None = None

    def __post_init__(self) -> None:
        allowed = {"condition_text", "file_span", "file_cell", "structured_input"}
        if self.kind not in allowed:
            raise ValueError(f"Недопустимый вид provenance: {self.kind}")
        if not self.source.strip():
            raise ValueError("Источник provenance не может быть пустым")
        if (self.start_offset is None) != (self.end_offset is None):
            raise ValueError("Оба смещения источника должны быть заданы одновременно")
        if self.start_offset is not None:
            if self.start_offset < 0 or self.end_offset is None or self.end_offset <= self.start_offset:
                raise ValueError("Некорректный диапазон смещений источника")
        if self.kind == "file_cell" and (not self.sheet or not self.cell):
            raise ValueError("Для file_cell обязательны имя листа и адрес ячейки")
        if self.kind == "file_span" and self.start_offset is None:
            raise ValueError("Для file_span обязателен диапазон смещений")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ExtractionContext:
    """Хранилище извлечённых параметров и отдельной ссылки для каждого параметра."""

    source_text: str = ""
    source_name: str = "<condition>"
    values: dict[str, Any] = field(default_factory=dict)
    provenance: dict[str, SourceRef] = field(default_factory=dict)

    def add_text(self, key: str, value: Any, start: int, end: int) -> None:
        if not key:
            raise ValueError("Ключ параметра не может быть пустым")
        if start < 0 or end <= start or end > len(self.source_text):
            raise ValueError(f"Параметр {key}: диапазон не находится в исходном тексте")
        self.values[key] = value
        self.provenance[key] = SourceRef(
            kind="condition_text",
            source=self.source_name,
            excerpt=self.source_text[start:end],
            start_offset=start,
            end_offset=end,
        )

    def add_cell(
        self,
        key: str,
        value: Any,
        file_path: str,
        sheet: str,
        cell: str,
        excerpt: str = "",
    ) -> None:
        self.values[key] = value
        self.provenance[key] = SourceRef(
            kind="file_cell",
            source=file_path,
            excerpt=excerpt,
            sheet=sheet,
            cell=cell,
        )

    def add_structured(self, key: str, value: Any, source: str, excerpt: str = "") -> None:
        self.values[key] = value
        self.provenance[key] = SourceRef(
            kind="structured_input", source=source, excerpt=excerpt
        )

    def require(self, *keys: str) -> dict[str, Any]:
        missing = [key for key in keys if key not in self.values]
        if missing:
            raise KeyError("Отсутствуют параметры: " + ", ".join(missing))
        return {key: self.values[key] for key in keys}

    def provenance_dict(self) -> dict[str, dict[str, Any]]:
        return {key: ref.to_dict() for key, ref in self.provenance.items()}

    def validate_complete(self) -> None:
        orphaned = sorted(set(self.values) - set(self.provenance))
        dangling = sorted(set(self.provenance) - set(self.values))
        if orphaned or dangling:
            raise ValueError(
                f"Неполный provenance: без источника={orphaned}, без значения={dangling}"
            )
