"""Custom exceptions for the entire project"""


class ParseError(Exception):
    """Raised when the input map file is malformed."""

    def __init__(self, message: str, line_number: int | None = None) -> None:
        self.message = message
        self.line_number = line_number

        if self.line_number is not None:
            text = f"Parse error on line {line_number}: {message}"
        else:
            text = f"Parse error: {message}"
        super().__init__(text)
