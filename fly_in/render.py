"""Renderer: colored terminal output for simulation turns."""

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
}
RESET = "\033[0m"


class Renderer:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.use_color = sys.stdout.isatty()
        
    def render(self, moves: list[str]) -> str:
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