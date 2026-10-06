"""Wyjątki biblioteki obróbki obrazów."""


class ImageOperationError(ValueError):
    """Nieprawidłowe parametry albo dane operacji na obrazie."""


class ImageLimitError(ImageOperationError):
    """Obraz lub maska przekracza dopuszczalny rozmiar."""
