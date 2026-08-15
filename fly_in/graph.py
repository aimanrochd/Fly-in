from fly_in.zone import Zone
from fly_in.connection import Connection
from fly_in.errors import ParseError


class Graph:
    def __init__(self) -> None:
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._connection_keys: set[tuple[str, str]] = set()
        self._start_name: str | None = None
        self._end_name: str | None = None
        self._adjacency: dict[str, list[tuple[str, Connection]]] = {}

    def add_zone(self, zone: Zone, index: int) -> None:
        if zone.name in self.zones:
            raise ParseError("duplicate name", index)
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
        """Return a defined zone differing from `name` only by stray
        characters, e.g. 'ai)man' for 'aiman'. None if there is none."""
        simple = "".join(c for c in name if c.isalnum())
        if simple == "":
            return None
        for defined in self.zones:
            if "".join(c for c in defined if c.isalnum()) == simple:
                return defined
        return None

    def add_connection(self, connection: Connection, index: int) -> None:
        for zone_name in (connection.zone_a, connection.zone_b):
            if zone_name not in self.zones:
                match = self.close_zone_name(zone_name)
                hint = f" (did you mean {match!r}?)" if match else ""
                raise ParseError(
                    f"{zone_name!r} is not a defined zone{hint}", index)
        if connection.key in self._connection_keys:
            raise ParseError("duplicate key", index)
        self.connections.append(connection)
        self._connection_keys.add(connection.key)

    @property
    def start(self) -> Zone:
        if self._start_name is None:
            raise ParseError("missing 'start_hub:' declaration")
        return self.zones[self._start_name]

    @property
    def end(self) -> Zone:
        if self._end_name is None:
            raise ParseError("missing 'end_hub:' declaration")
        return self.zones[self._end_name]

    def validate(self) -> None:
        if self._start_name is None:
            raise ParseError("missing 'start_hub:' declaration")
        if self._end_name is None:
            raise ParseError("missing 'end_hub:' declaration")

    def build_adjacency(self) -> None:
        self._adjacency = {zone: [] for zone in self.zones}
        for con in self.connections:
            self._adjacency[con.zone_a].append((con.zone_b, con))
            self._adjacency[con.zone_b].append((con.zone_a, con))

    def neighbours(self, name: str) -> list[tuple[str, Connection]]:
        return self._adjacency[name]

    def connection_between(self, a: str, b: str) -> Connection:
        """Return the connection joining two adjacent zones.

        Raises:
            ValueError: If the zones are not directly connected.
        """
        for neighbour, connection in self.neighbours(a):
            if neighbour == b:
                return connection
        raise ValueError(f"{a!r} and {b!r} are not connected")
