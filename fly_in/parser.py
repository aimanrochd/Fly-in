"""Parser: turn a map file into a Graph plus a drone count."""

from fly_in.connection import Connection
from fly_in.errors import ParseError
from fly_in.graph import Graph
from fly_in.zone import Zone, ZoneType


class ParseResult:
    """Bundle of what the parser produces from one file.

    Attributes:
        nb_drones: Number of drones to route.
        graph: The fully built network graph.
    """

    def __init__(self, nb_drones: int, graph: Graph) -> None:
        self.nb_drones = nb_drones
        self.graph = graph


class Parser:
    """Reads the Fly-in map format and constructs a Graph."""

    def parse_file(self, path: str) -> ParseResult:
        """Read and parse a map file from disk.

        Args:
            path: Path to the map file.

        Returns:
            A ParseResult with the drone count and graph.

        Raises:
            ParseError: If the file cannot be read, or on any
                malformed input (see parse_lines).
        """
        try:
            with open(path, 'r') as map_file:
                lines = map_file.readlines()
        except OSError as err:
            raise ParseError(f"cannot read file {path!r}: {err}") from err
        return self.parse_lines(lines)

    def parse_lines(self, lines: list[str]) -> ParseResult:
        """Parse the map from a list of raw lines.

        Args:
            lines: The file contents, one string per line.

        Returns:
            A ParseResult with the drone count and graph.

        Raises:
            ParseError: On any malformed input.
        """
        graph = Graph()
        nb_drones: int | None = None

        for index, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue

            if line.startswith("nb_drones:"):
                if nb_drones is not None:
                    raise ParseError(
                        "duplicate 'nb_drones:' declaration", index
                    )
                nb_drones = self._parse_nb_drones(line, index)
            elif line.startswith("connection:"):
                self._parse_connection(line, index, graph)
            elif line.startswith(("start_hub:", "end_hub:", "hub:")):
                self._parse_zone(line, index, graph)
            else:
                raise ParseError(f"unrecognised line: {line!r}", index)
        if nb_drones is None:
            raise ParseError("missing 'nb_drones:' declaration")

        _ = graph.start
        _ = graph.end

        graph.build_adjacency()
        return ParseResult(nb_drones, graph)

    # --- one handler per line type (private) ---
    def _parse_nb_drones(self, line: str, index: int) -> int:
        """Parse a 'nb_drones: <positive_integer>' line.

        Args:
            line: The full stripped line, e.g. ``"nb_drones: 5"``.
            index: Source line number, for error reporting.

        Returns:
            The number of drones to route.

        Raises:
            ParseError: If the value is missing or not a positive
                integer.
        """
        _, _, value = line.partition(":")
        return self._positive_int(value.strip(), "nb_drones", index)

    def _parse_zone(self, line: str, index: int, graph: Graph) -> None:
        """Parse a zone declaration line and register it on the graph.

        Handles all three zone prefixes: ``start_hub:``, ``end_hub:``
        and ``hub:``.

        Args:
            line: The full stripped line, e.g.
                ``"hub: roof1 3 4 [zone=restricted color=red]"``.
            index: Source line number, for error reporting.
            graph: The graph to register the new zone on.

        Raises:
            ParseError: On any malformed field (bad name, coordinates,
                or metadata), or via ``graph.add_zone`` for duplicate
                names or a second start/end hub.
        """
        prefix, _, rest = line.partition(":")
        is_start = prefix == "start_hub"
        is_end = prefix == "end_hub"

        head, metadata = self._split_metadata(rest, index)
        fields = head.split()
        if len(fields) != 3:
            raise ParseError(
                f"expected '<name> <x> <y>', got {head!r}", index
            )
        name, x_raw, y_raw = fields

        if "-" in name or " " in name:
            raise ParseError(
                f"zone name {name!r} must not contain dashes or spaces",
                index,
            )

        try:
            x, y = int(x_raw), int(y_raw)
        except ValueError as err:
            raise ParseError(
                f"zone coordinates must be integers, got "
                f"{x_raw!r} {y_raw!r}",
                index,
            ) from err

        zone_type, color, max_drones = self._read_zone_metadata(
            metadata, index, is_hub=not (is_start or is_end)
        )

        zone = Zone(
            name=name, x=x, y=y, zone_type=zone_type, color=color,
            max_drones=max_drones, is_start=is_start, is_end=is_end,
        )
        graph.add_zone(zone, index)

    def _parse_connection(self, line: str, index: int,
                          graph: Graph) -> None:
        """Parse a connection declaration line and register it.

        Args:
            line: The full stripped line, e.g.
                ``"connection: corridorA-tunnelB [max_link_capacity=2]"``.
            index: Source line number, for error reporting.
            graph: The graph to register the new connection on.

        Raises:
            ParseError: If the ``<zone1>-<zone2>`` head is malformed,
                or via ``graph.add_connection`` for unknown zones or a
                duplicate connection.
        """
        _, _, rest = line.partition(":")
        head, metadata = self._split_metadata(rest, index)

        if " " in head:
            raise ParseError(
                f"expected '<zone1>-<zone2>', got {head!r}", index
            )

        zone_a, sep, zone_b = head.partition("-")
        if not sep or not zone_a or not zone_b or "-" in zone_b:
            raise ParseError(
                f"expected '<zone1>-<zone2>', got {head!r}", index
            )

        max_link_capacity = self._read_link_metadata(metadata, index)

        connection = Connection(zone_a, zone_b, max_link_capacity)
        graph.add_connection(connection, index)

    # --- shared helpers (private) ---
    def _split_metadata(self, text: str,
                        index: int) -> tuple[str, dict[str, str]]:
        """Split a line's remainder into its head and metadata dict.

        Args:
            text: Everything after the line's ``prefix:``, e.g.
                ``"roof1 3 4 [zone=restricted color=red]"``.
            index: Source line number, for error reporting.

        Returns:
            A tuple of (head, metadata), where head is the text before
            the optional ``[...]`` block, and metadata maps each
            ``key=value`` tag found inside it.

        Raises:
            ParseError: If a ``[``/``]`` is present without forming a
                single, well-formed trailing block, or if a tag inside
                it isn't a valid ``key=value`` pair.
        """
        text = text.strip()
        if "[" not in text:
            if "]" in text:
                raise ParseError("unmatched ']' in line", index)
            return text, {}

        head, _, bracketed = text.partition("[")
        if "]" in head or not bracketed.endswith("]"):
            raise ParseError("malformed metadata block", index)

        body = bracketed[:-1]
        if "[" in body or "]" in body:
            raise ParseError("malformed metadata block", index)

        metadata: dict[str, str] = {}
        for token in body.split():
            key, sep, value = token.partition("=")
            if not sep or not key or not value:
                raise ParseError(f"invalid metadata tag {token!r}", index)
            if key in metadata:
                raise ParseError(f"duplicate metadata key {key!r}", index)
            metadata[key] = value

        return head.strip(), metadata

    def _read_zone_metadata(self, metadata: dict[str, str], index: int,
                            is_hub: bool) -> tuple[ZoneType, str | None, int]:
        """Interpret a zone's metadata tags.

        Args:
            metadata: The parsed ``key=value`` tags from the zone
                line.
            index: Source line number, for error reporting.
            is_hub: True for a regular ``hub:`` zone, where max_drones
                is enforced. False for the start/end hubs, where any
                max_drones tag is ignored (those zones have unlimited
                capacity).

        Returns:
            A tuple of (zone_type, color, max_drones).

        Raises:
            ParseError: If the metadata contains an unknown tag, an
                invalid zone type, or (on a regular hub) a max_drones
                value that isn't a positive integer.
        """
        allowed = {"zone", "color", "max_drones"}
        unknown = set(metadata) - allowed
        if unknown:
            raise ParseError(
                f"unknown zone metadata tag(s): "
                f"{', '.join(sorted(unknown))}",
                index,
            )

        raw_type = metadata.get("zone", ZoneType.NORMAL.value)
        try:
            zone_type = ZoneType(raw_type)
        except ValueError as err:
            raise ParseError(
                f"invalid zone type {raw_type!r}", index
            ) from err

        color = metadata.get("color")

        max_drones = 1
        if is_hub and "max_drones" in metadata:
            max_drones = self._positive_int(
                metadata["max_drones"], "max_drones", index
            )

        return zone_type, color, max_drones

    def _read_link_metadata(self, metadata: dict[str, str],
                            index: int) -> int:
        """Interpret a connection's metadata tags.

        Args:
            metadata: The parsed ``key=value`` tags from the
                connection line.
            index: Source line number, for error reporting.

        Returns:
            The connection's max_link_capacity (default 1).

        Raises:
            ParseError: If the metadata contains an unknown tag, or
                max_link_capacity isn't a positive integer.
        """
        allowed = {"max_link_capacity"}
        unknown = set(metadata) - allowed
        if unknown:
            raise ParseError(
                f"unknown connection metadata tag(s): "
                f"{', '.join(sorted(unknown))}",
                index,
            )

        if "max_link_capacity" not in metadata:
            return 1

        return self._positive_int(
            metadata["max_link_capacity"], "max_link_capacity", index
        )

    def _positive_int(self, value: str, field: str, index: int) -> int:
        """Parse and validate a positive integer field.

        Args:
            value: The raw string to convert.
            field: Name of the field, used in error messages.
            index: Source line number, for error reporting.

        Returns:
            The parsed integer.

        Raises:
            ParseError: If value is not an integer, or not strictly
                positive.
        """
        try:
            number = int(value)
        except ValueError as err:
            raise ParseError(
                f"{field} must be an integer, got {value!r}", index
            ) from err

        if number <= 0:
            raise ParseError(
                f"{field} must be a positive integer, got {number}", index
            )

        return number
