"""Graph: the network of zones and the connections between them."""

from fly_in.connection import Connection
from fly_in.errors import ParseError
from fly_in.zone import Zone


class Graph:
    """A custom, library-free graph of zones and connections."""

    def __init__(self) -> None:
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._adjacency: dict[str, list[tuple[str, Connection]]] = {}
        self._start_name: str | None = None
        self._end_name: str | None = None
