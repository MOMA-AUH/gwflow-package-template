from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TextInput:
    path: str | Path

    def __post_init__(self):
        if not isinstance(self.path, (str, Path)) or not Path(self.path).name:
            raise ValueError("Provide a text file path")
