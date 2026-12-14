from dataclasses import dataclass


@dataclass(frozen=True)
class CountParameters:
    """Minimum number of characters per line, excluding the line ending."""

    minimum_length: int = 0

    def __post_init__(self):
        if type(self.minimum_length) is not int or self.minimum_length < 0:
            raise ValueError("minimum_length must be a nonnegative integer")
