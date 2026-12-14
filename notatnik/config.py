"""Konfiguracja AI jest odczytywana dopiero po jawnym żądaniu użytkownika."""
from dataclasses import dataclass
import json
import math
from pathlib import Path


@dataclass(frozen=True)
class AIConfig:
    model: str = "qwen3:0.6b"
    timeout_seconds: float = 60.0

    def __post_init__(self):
        if not isinstance(self.model, str) or not self.model.strip() or "cloud" in self.model.lower():
            raise ValueError("Podaj nazwę lokalnego modelu Ollama (bez :cloud).")
        if isinstance(self.timeout_seconds, bool) or not isinstance(self.timeout_seconds, (int, float)) or not math.isfinite(self.timeout_seconds) or not 0 < self.timeout_seconds <= 600:
            raise ValueError("Timeout musi być liczbą z zakresu (0, 600] sekund.")

    @classmethod
    def load(cls, path: str | Path = "config.json"):
        path = Path(path)
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                raise ValueError("Konfiguracja musi być obiektem JSON.")
            return cls(**data)
        except (OSError, ValueError, TypeError) as error:
            raise ValueError("Niepoprawny config.json. Sprawdź model i timeout_seconds.") from error
