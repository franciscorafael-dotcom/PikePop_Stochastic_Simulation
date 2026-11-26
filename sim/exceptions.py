"""Domain-specific exceptions used by the pike population model."""


class NoChildException(Exception):
    """Raised when a fish does not produce a recruit during an update."""
