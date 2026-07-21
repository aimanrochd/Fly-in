"""Graph: the network of zones and the connections between them."""

from fly_in.connection import Connection
from fly_in.errors import ParseError
from fly_in.zone import Zone


class Graph:
    """A custom, library-free graph of zones and connections."""

    def __init__(self) -> None:
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._connection_keys: set[frozenset[str]] = set()
        self._adjacency: dict[str, list[tuple[str, Connection]]] = {}
        self._start_name: str | None = None
        self._end_name: str | None = None

    def add_zone(self, zone: Zone, index: int) -> None:
        """Register a new zone.

        Args:
            zone: The zone to add.
            index: Source line number, for error reporting.

        Raises:
            ParseError: On a duplicate name or a second start/end hub.
        """
        if zone.name in self.zones:
            raise ParseError(f"duplicate zone name {zone.name!r}", index)

        if zone.is_start:
            if self._start_name is not None:
                raise ParseError("duplicate 'start_hub:' declaration", index)
            self._start_name = zone.name

        if zone.is_end:
            if self._end_name is not None:
                raise ParseError("duplicate 'end_hub:' declaration", index)
            self._end_name = zone.name

        self.zones[zone.name] = zone

    def add_connection(self, connection: Connection, index: int) -> None:
        """Register a new connection.

        Args:
            connection: The connection to add.
            index: Source line number, for error reporting.

        Raises:
            ParseError: If an endpoint is unknown or the connection
                (in either direction) was already declared.
        """
        for name in (connection.zone_a, connection.zone_b):
            if name not in self.zones:
                raise ParseError(
                    f"connection references undefined zone {name!r}", index
                )

        if connection.key in self._connection_keys:
            raise ParseError(
                f"duplicate connection "
                f"{connection.zone_a!r}-{connection.zone_b!r}",
                index,
            )

        self.connections.append(connection)
        self._connection_keys.add(connection.key)

    @property
    def start(self) -> Zone:
        """The unique start zone.

        Raises:
            ParseError: If no 'start_hub:' was declared.
        """
        if self._start_name is None:
            raise ParseError("missing 'start_hub:' declaration")
        return self.zones[self._start_name]

    @property
    def end(self) -> Zone:
        """The unique end zone.

        Raises:
            ParseError: If no 'end_hub:' was declared.
        """
        if self._end_name is None:
            raise ParseError("missing 'end_hub:' declaration")
        return self.zones[self._end_name]

    def build_adjacency(self) -> None:
        """Build the adjacency list from the registered connections."""
        self._adjacency = {name: [] for name in self.zones}
        for connection in self.connections:
            a, b = connection.zone_a, connection.zone_b
            self._adjacency[a].append((b, connection))
            self._adjacency[b].append((a, connection))
