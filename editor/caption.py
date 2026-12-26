from dataclasses import dataclass


@dataclass(frozen=True)
class Caption:
    """Texto sobre o vídeo. Tamanho e centro são frações do quadro de saída."""

    text: str
    start: float
    duration: float
    font: str = "Segoe UI"
    size: float = 0.1
    color: str = "#ffffff"
    bold: bool = False
    italic: bool = False
    underline: bool = False
    x: float = 0.5
    y: float = 0.85

    @property
    def end(self) -> float:
        return self.start + self.duration

    def is_visible_at(self, position: float) -> bool:
        return self.start <= position < self.end
