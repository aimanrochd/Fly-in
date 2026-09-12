"""Parser: turn a map file into a validated Graph plus a drone count."""

from fly_in.errors import ParseError
from fly_in.graph import Graph
from fly_in.zone import Zone, ZoneType
from fly_in.connection import Connection


class Parser:
    """Reads the Fly-in map format and constructs a Graph.

    The file is read top to bottom in a single pass, which enforces the
    rule that connections may only link previously defined zones. This
    class validates what a single line can tell you — field counts,
    integer coordinates, bracket matching, key=value shape, dashes in
    names. Graph validates what only the whole collection can tell you.

    Every failure raises ParseError carrying a line number, so main can
    catch one exception type and no traceback reaches the user.
    """

    def _positive_int(self, value: str, field: str, index: int) -> int:
        """Convert a metadata value to a strictly positive integer.

        Shared by nb_drones, max_drones and max_link_capacity, which all
        have the same rule, so the message stays consistent across them.

        Args:
            value: The raw string from the map file.
            field: Field name, used in the error message.
            index: Source line number, for error reporting.

        Returns:
            The parsed integer.

        Raises:
            ParseError: If the value is not an integer, or not positive.
        """
        try:
            result = int(value)
        except ValueError:
            raise ParseError(
                f"{field} must be a positive integer, got {value}", index)
        if result <= 0:
            raise ParseError(
                f"{field} must be a positive integer, got {result}", index)
        return result

    def parse_file(self, path: str) -> tuple[int, Graph]:
        """Read a map file and build the graph it describes.

        Comments are stripped first, so the rest of the parsing never
        sees them. Each remaining line is classified by the tag before
        its colon and handled by the matching branch. Zone and
        connection objects are created and handed to the graph, which
        applies the collection-level rules.

        Args:
            path: Path to the map file.

        Returns:
            A tuple of the drone count and the fully built graph.

        Raises:
            ParseError: If the file cannot be read, or on any malformed
                line, invalid metadata, or graph-level rule violation.
        """
        try:
            with open(path, 'r') as map:
                graph = Graph()
                lines = map.readlines()
                nb_drones: int | None = None
                first_content_line = True
                for index, line in enumerate(lines, 1):
                    line = line.split('#')[0].rstrip()
                    if not line:
                        continue

                    if ':' not in line:
                        raise ParseError(
                            f"missing ':' after the line tag, got {line}",
                            index)

                    before, sep, after = line.partition(':')
                    if not after.startswith(' '):
                        raise ParseError(
                            f"missing space after colon in '{before}:'", index
                        )

                    if before != before.rstrip():
                        raise ParseError(
                            f"unexpected space before ':' in {before + sep} "
                            f"— write "
                            f"'{before.rstrip()}:' with no space before the "
                            "colon",
                            index)

                    tag = before.lower().strip()
                    after_content = after.strip()

                    if tag == "nb_drones" and not first_content_line:
                        raise ParseError(
                            "nb_drones must be the first line", index)

                    if tag == "nb_drones":
                        nb_drones = self._positive_int(
                            after_content, "nb_drones", index)
                    elif tag in ("start_hub", "end_hub", "hub"):
                        is_start = True if tag == "start_hub" else False
                        is_end = True if tag == "end_hub" else False

                        first, second = self._split_metadata(
                            after_content, 3, index)
                        name, x, y = self._parse_zone_fields(first, index)
                        metadata = self._parse_metadata(second, index)
                        allowed = {'zone', 'color', 'max_drones'}
                        unknown = set(metadata) - allowed
                        if unknown:
                            raise ParseError(
                                f"unknown metadata key(s): "
                                f"{', '.join(unknown)}", index)

                        if is_start or is_end:
                            if 'max_drones' in metadata:
                                del metadata['max_drones']
                            if metadata.get('zone') == 'blocked':
                                metadata['zone'] = 'normal'

                        raw_type = metadata.get('zone', 'normal')
                        try:
                            zone_type = ZoneType(raw_type)
                        except ValueError:
                            raise ParseError(
                                f"invalid zone type {raw_type}", index
                            )
                        max_drones = self._positive_int(
                            metadata.get('max_drones', '1'),
                            "max_drones", index)
                        color = metadata.get('color')
                        zone = Zone(name, x, y, zone_type, color, max_drones,
                                    is_start, is_end)
                        graph.add_zone(zone, index)
                    elif tag == "connection":
                        first, second = self._split_metadata(
                            after_content, 1, index)
                        metadata = self._parse_metadata(second, index)
                        allowed = {'max_link_capacity'}
                        unknown = set(metadata) - allowed
                        if unknown:
                            raise ParseError(
                                f"unknown metadata key(s): "
                                f"{', '.join(unknown)}", index)
                        max_link_capacity = self._positive_int(
                            metadata.get('max_link_capacity', '1'),
                            "max_link_capacity", index)
                        zone_a, zone_b = self._parse_connection_head(
                            first, index)
                        connection = Connection(
                            zone_a, zone_b, max_link_capacity)
                        graph.add_connection(connection, index)
                    else:
                        raise ParseError(
                            f"unknown line tag {tag} — expected one of "
                            f"nb_drones, start_hub, end_hub, hub, connection",
                            index)
                    first_content_line = False
            if nb_drones is None:
                raise ParseError("missing 'nb_drones:' declaration")
            graph.validate()
            graph.build_adjacency()
            return nb_drones, graph
        except OSError as err:
            raise ParseError(f"cannot read file {path}: {err}") from err

    def _split_metadata(self, text: str, count: int,
                        index: int) -> tuple[str, str]:
        """Split a line body into its leading fields and its metadata.

        The fields come first, so whatever follows them is the metadata
        block and must be written '[key=value ...]'. Splitting on field
        count rather than on the bracket means a bracket inside a zone
        name is harmless: the name is simply the first field.

        Args:
            text: Everything after the line's tag and colon.
            count: How many fields precede the metadata — three for a
                zone, one for a connection.
            index: Source line number, for error reporting.

        Returns:
            A tuple of the joined fields and the metadata body without
            its brackets.

        Raises:
            ParseError: If the trailing text is not a single, closed
                '[...]' group.
        """
        ######################
        parts = text.split(None, count)
        head = " ".join(parts[:count])
        rest = parts[count].strip() if len(parts) > count else ""
        if rest == "":
            return head, ""
        if not rest.startswith('[') or not rest.endswith(']'):
            raise ParseError(
                f"expected a metadata block '[key=value ...]', got {rest}",
                index)
        body = rest[1:-1]
        if '[' in body or ']' in body:
            raise ParseError(
                f"the metadata block must be a single '[...]' group, "
                f"got {rest}", index)
        return head, body

    def _parse_zone_fields(
            self, head: str, index: int) -> tuple[str, int, int]:
        """Parse a zone's name and its two integer coordinates.

        The field count is checked before unpacking, so a malformed line
        produces a clear message rather than an unpacking error. Dashes
        are rejected in names because connections use '-' as their
        separator, which would otherwise make 'a-b-c' ambiguous.

        Args:
            head: The fields before any metadata, e.g. 'roof1 3 4'.
            index: Source line number, for error reporting.

        Returns:
            A tuple of the name and the x and y coordinates.

        Raises:
            ParseError: On the wrong field count, a dash in the name, or
                non-integer coordinates.
        """
        fields = head.split()
        if len(fields) != 3:
            raise ParseError(
                f"expected '<name> <x> <y>', got {len(fields)} fields", index
            )
        zone, x_raw, y_raw = fields
        if '-' in zone:
            raise ParseError(
                f"zone name {zone} must not contain '-' "
                f"(connections use '-' as separator)", index
            )
        try:
            x = int(x_raw)
            y = int(y_raw)
        except ValueError:
            raise ParseError(
                f"zone coordinates must be integers, got "
                f"{x_raw} {y_raw}", index)
        return zone, x, y

    def _parse_metadata(self, body: str, index: int) -> dict[str, str]:
        """Parse a metadata body into key/value pairs.

        A dict because the subject allows the tags in any order. Values
        stay strings: converting max_drones to a number needs to know
        that it is numeric, which is the caller's knowledge, not this
        function's.

        Args:
            body: The metadata block without its brackets.
            index: Source line number, for error reporting.

        Returns:
            The parsed tags. Empty when there was no metadata.

        Raises:
            ParseError: On a item with no '=', an empty key or value, or
                the same key twice.
        """
        metadata: dict[str, str] = {}
        items = body.split()
        for item in items:
            key, sep, value = item.partition('=')
            if sep == "":
                raise ParseError(
                    f"metadata tag {item} must be written 'key=value'",
                    index)
            if key == "":
                raise ParseError(
                    f"metadata tag {item} has an empty key", index)
            if value == "":
                raise ParseError(
                    f"metadata tag {item} has an empty value", index)
            if key in metadata:
                raise ParseError(
                    f"metadata key {key} given more than once", index)
            metadata[key] = value
        return metadata

    def _parse_connection_head(self, head: str, index: int) -> tuple[str, str]:
        """Split a connection head into its two zone names.

        Because zone names may not contain dashes, a single '-' splits
        the pair unambiguously. A second dash means more than two names
        were given.

        Args:
            head: The text before any metadata, e.g. 'corridorA-tunnelB'.
            index: Source line number, for error reporting.

        Returns:
            The two zone names.

        Raises:
            ParseError: If there is no dash, either side is empty, or
                more than one dash is present.
        """
        if '-' not in head:
            raise ParseError(
                f"expected '<zone1>-<zone2>', got {head}", index)
        if head.startswith('-'):
            raise ParseError(
                f"connection is missing its first zone name, got {head}",
                index)
        if head.endswith('-'):
            raise ParseError(
                f"connection is missing its second zone name, got {head}",
                index)
        before, _, after = head.partition('-')
        if '-' in after:
            raise ParseError(
                f"expected exactly two zone names, got {head}", index)
        return before, after
