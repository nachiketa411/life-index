from typing import Protocol

import numpy as np


class EmbeddingModel(Protocol):
    """What LifeIndex needs from an embedding model.

    Any object with these two methods works. It doesn't have to inherit
    from this class.
    """
    def encode(self, texts: list[str]) -> np.ndarray:
        """Return one vector per text, as the rows of an array."""
        ...

    def get_embedding_dimension(self) -> int:
        """Return how many numbers each vector has."""
        ...