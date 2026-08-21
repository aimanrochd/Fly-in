"""Graph: the network of zones and the connections between them."""

from fly_in.zone import Zone
from fly_in.connection import Connection
from fly_in.errors import ParseError


class Graph:
    """A custom, library-free graph of zones and connections.

    Graph owns every validation rule that needs more than one line of
    the map file: duplicate names, duplicate connections, connections
    pointing at undefined zones, and exactly one start and end hub.
    The parser validates line syntax; the graph validates the
    collection, because only the collection can answer those questions.

    Attributes:
        zones: Zones by name. A dict because every access is by name.
        connections: Every connection, iterated whole when building
            the adjacency list.
    """
    def __init__(self) -> None:
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._connection_keys: set[tuple[str, str]] = set()
        self._start_name: str | None = None
        self._end_name: str | None = None
        self._adjacency: dict[str, list[tuple[str, Connection]]] = {}

    def add_zone(self, zone: Zone, index: int) -> None:
        """Register a zone after checking it against the collection.

        Nothing is stored until all three checks pass, so a rejected
        zone never leaves the graph half-valid.

        Args:
            zone: The zone to add.
            index: Source line number, for error reporting.

        Raises:
            ParseError: On a duplicate name, or a second start or end
                hub.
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

    def close_zone_name(self, name: str) -> str | None:
        """Find a defined zone that differs only by stray characters.

        Used to suggest a correction when a connection references a
        name that does not exist, e.g. 'ai)man' for 'aiman'.

        Args:
            name: The undefined name from the map file.

        Returns:
            The closest defined zone name, or None if there is none.
        """
        simple = "".join(c for c in name if c.isalnum())
        if simple == "":
            return None
        for defined in self.zones:
            if "".join(c for c in defined if c.isalnum()) == simple:
                return defined
        return None

    def add_connection(self, connection: Connection, index: int) -> None:
        """Register a connection after checking both of its endpoints.

        This is where the subject's rule that connections must link
        previously defined zones is enforced. Because the parser makes
        a single forward pass, a connection sees every zone declared
        above it and none below.

        Args:
            connection: The connection to add.
            index: Source line number, for error reporting.

        Raises:
            ParseError: If an endpoint is not a defined zone, or if the
                same connection was already declared in either
                direction.
        """
        for zone_name in (connection.zone_a, connection.zone_b):
            if zone_name not in self.zones:
                match = self.close_zone_name(zone_name)
                hint = f" (did you mean {match!r}?)" if match else ""
                raise ParseError(
                    f"{zone_name!r} is not a defined zone{hint}", index)
        if connection.key in self._connection_keys:
            raise ParseError(
                f"connection {connection.zone_a}-{connection.zone_b} "
                f"was already declared", index)
        self.connections.append(connection)
        self._connection_keys.add(connection.key)

    @property
    def start(self) -> Zone:
        """The unique start hub.

        Raising here rather than returning None means callers get a
        real Zone and mypy can narrow the type.

        Raises:
            ParseError: If no start hub was declared.
        """
        if self._start_name is None:
            raise ParseError("missing 'start_hub:' declaration")
        return self.zones[self._start_name]

    @property
    def end(self) -> Zone:
        """The unique end hub.

        Raising here rather than returning None means callers get a
        real Zone and mypy can narrow the type.

        Raises:
            ParseError: If no end hub was declared.
        """
        if self._end_name is None:
            raise ParseError("missing 'end_hub:' declaration")
        return self.zones[self._end_name]

    def validate(self) -> None:
        """Check the graph has both hubs, once parsing has finished.

        Duplicates the checks in the start and end properties on
        purpose: running them here reports a missing hub alongside the
        other parse errors, instead of surfacing later inside the
        pathfinder, far from the cause.

        Raises:
            ParseError: If the start or end hub is missing.
        """
        if self._start_name is None:
            raise ParseError("missing 'start_hub:' declaration")
        if self._end_name is None:
            raise ParseError("missing 'end_hub:' declaration")

    def build_adjacency(self) -> None:
        """Precompute each zone's neighbours and the links to them.

        Rebuilt from scratch so calling it twice cannot double the
        entries, and every zone gets a list even with no connections,
        so neighbours() returns [] instead of raising. Each connection
        is added in both directions, since connections are
        bidirectional.
        """
        self._adjacency = {zone: [] for zone in self.zones}
        for con in self.connections:
            self._adjacency[con.zone_a].append((con.zone_b, con))
            self._adjacency[con.zone_b].append((con.zone_a, con))

    def neighbours(self, name: str) -> list[tuple[str, Connection]]:
        """Return the zones reachable from here and the links used.

        O(1) thanks to build_adjacency. Scanning every connection per
        call would be O(E), and the pathfinder calls this once per zone
        it visits.

        Args:
            name: The zone to look up.

        Returns:
            Pairs of (neighbour name, connection).
        """
        return self._adjacency[name]

    def connection_between(self, a: str, b: str) -> Connection:
        """Return the connection joining two adjacent zones.

        Args:
            a: One zone name.
            b: The other zone name.

        Returns:
            The connection linking them.

        Raises:
            ValueError: If the zones are not directly connected, which
                means a caller is confused about the graph.
        """
        for neighbour, connection in self.neighbours(a):
            if neighbour == b:
                return connection
        raise ValueError(f"{a!r} and {b!r} are not connected")
