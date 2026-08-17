"""Custom exceptions for the entire project."""


class ParseError(Exception):
    """Raised when the input map file is malformed.

    Every failure in parsing and graph construction raises this, so
    main can catch a single type in one place and no traceback ever
    reaches the user.

    Attributes:
        message: What went wrong.
        line_number: Source line, or None for whole-file problems such
            as a missing start hub.
    """

    def __init__(self, message: str, line_number: int | None = None) -> None:
        """Build the error text, including the line number when known.

        Args:
            message: Description of the problem.
            line_number: Source line, omitted for file-level errors.
        """
        self.message = message
        self.line_number = line_number

        if self.line_number is not None:
            text = f"Parse error on line {line_number}: {message}"
        else:
            text = f"Parse error: {message}"
        super().__init__(text)
