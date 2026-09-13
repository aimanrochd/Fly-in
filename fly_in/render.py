"""Renderer: formats a turn's drone moves for display."""

import sys

from fly_in.graph import Graph

COLORS = {
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "gray": "\033[90m",
    "grey": "\033[90m",
    "white": "\033[37m",
    "purple": "\033[38;5;93m",
    "orange": "\033[38;5;208m",
    "gold": "\033[38;5;220m",
    "brown": "\033[38;5;130m",
    "maroon": "\033[38;5;88m",
    "crimson": "\033[38;5;160m",
    "violet": "\033[38;5;177m",
    "black": "\033[38;5;240m",
    "darkred": "\033[38;5;52m",
}
RESET = "\033[0m"


class Renderer:
    """Formats a turn's moves with the colors from the map file.

    Attributes:
        graph: The zone network, used to look up each destination
            zone's declared color.
        use_color: Whether to emit ANSI color codes. False when stdout
            is not a terminal, so piped output stays plain.
    """
    def __init__(self, graph: Graph) -> None:
        """Store the graph and detect whether output is a terminal.

        Args:
            graph: The zone network, used to look up zone colors when
                rendering.
        """
        self.graph = graph
        self.use_color = sys.stdout.isatty()

    def render(self, moves: list[str]) -> str:
        """Build one output line from a turn's moves.

        Colors are applied only when stdout is a terminal, so piped
        output stays plain and parseable.

        Args:
            moves: Move tokens, e.g. 'D1-corridorA'.

        Returns:
            The moves joined by spaces, colored where applicable.
        """
        result: list[str] = []
        for move in moves:
            drone, _, destination = move.partition('-')
            zone = self.graph.zones.get(destination)
            if zone and zone.color and self.use_color:
                color_code = COLORS.get(zone.color.lower(), "")
                result.append(f"{drone}-{color_code}{destination}{RESET}")
            else:
                result.append(move)
        return " ".join(result)
