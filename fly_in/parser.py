from fly_in.errors import ParseError
from fly_in.graph import Graph
from fly_in.zone import Zone, ZoneType
from fly_in.connection import Connection


class Parser:
    """Reads the Fly-in map format and constructs a Graph."""

    def _positive_int(self, value: str, field: str, index: int) -> int:
        try:
            result = int(value)
        except ValueError:
            raise ParseError(f"{value} in the {field} is a bad value", index)
        if result <= 0:
            raise ParseError(f"the value of {result} is a bad value", index)
        return result

    def parse_file(self, path: str) -> tuple[int, Graph]:
        try:
            with open(path, 'r') as map:
                graph = Graph()
                lines = map.readlines()
                nb_drones: int | None = None
                first_content_line = True
                for index, line in enumerate(lines, 1):
                    line = line.split('#')[0].rstrip()
                    if not line or not line.strip():
                        continue

                    if ':' not in line:
                        raise ParseError("unrecognised line", index)

                    before, sep, after = line.partition(':')

                    if not after.startswith(' '):
                        raise ParseError(
                            f"missing space after colon in '{before}:'", index
                        )

                    tag = before.lower().strip()
                    after_content = after.strip()

                    if tag == "nb_drones" and not first_content_line:
                        raise ParseError(
                            "nb_drones must be the first line", index)

                    if tag == "nb_drones":
                        nb_drones = self._positive_int(
                            after_content, "nb_drones", index)
                    elif tag in ("start_hub", "end_hub", "hub"):
                        is_start = (tag == "start_hub")
                        is_end = (tag == "end_hub")

                        first, second = self._split_metadata(
                            after_content, 3, index)
                        name, x, y = self._parse_zone_fields(first, index)
                        metadata = self._parse_metadata(second, index)
                        allowed = {'zone', 'color', 'max_drones'}
                        unknown = set(metadata) - allowed
                        if unknown:
                            raise ParseError(
                                f"unknown metadata key(s): {unknown}", index)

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
                                f"invalid zone type {raw_type!r}", index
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
                                f"unknown metadata key(s): {unknown}", index)
                        max_link_capacity = self._positive_int(
                            metadata.get('max_link_capacity', '1'),
                            "max_link_capacity", index)
                        zone_a, zone_b = self._parse_connection_head(
                            first, index)
                        connection = Connection(
                            zone_a, zone_b, max_link_capacity)
                        graph.add_connection(connection, index)
                    else:
                        raise ParseError("unrecognised line", index)
                    first_content_line = False
            graph.validate()
            graph.build_adjacency()
            if nb_drones is None:
                raise ParseError("there is no nb_drones")
            return nb_drones, graph
        except OSError as err:
            raise ParseError(f"cannot read file {path!r}: {err}") from err

    def _split_metadata(self, text: str, count: int,
                        index: int) -> tuple[str, str]:
        """Split a line body into its first `count` fields and its metadata.

        The fields come first, so anything left after them is the metadata
        block and must be written '[key=value ...]'. Brackets inside a zone
        name are harmless: the name is simply the first field.
        """
        parts = text.split(None, count)
        head = " ".join(parts[:count])
        rest = parts[count].strip() if len(parts) > count else ""
        if rest == "":
            return head, ""
        if not rest.startswith('[') or not rest.endswith(']'):
            raise ParseError(
                f"expected a metadata block '[key=value ...]', got {rest!r}",
                index)
        body = rest[1:-1]
        if '[' in body or ']' in body:
            raise ParseError(
                f"the metadata block must be a single '[...]' group, "
                f"got {rest!r}", index)
        return head, body

    def _parse_zone_fields(
            self, head: str, index: int) -> tuple[str, int, int]:
        fields = head.split()
        if len(fields) != 3:
            raise ParseError(
                f"expected '<name> <x> <y>', got {len(fields)} fields", index
            )
        zone, x_raw, y_raw = fields
        if '-' in zone:
            raise ParseError(
                f"zone name {zone!r} must not contain '-' "
                f"(connections use '-' as separator)", index
            )
        try:
            x = int(x_raw)
            y = int(y_raw)
        except ValueError:
            raise ParseError("x or y is not a integer", index)
        return zone, x, y

    def _parse_metadata(self, body: str, index: int) -> dict[str, str]:
        metadata: dict[str, str] = {}
        tokens = body.split()
        for token in tokens:
            key, sep, value = token.partition('=')
            if sep == "":
                raise ParseError("there was no = at all", index)
            if key == "":
                raise ParseError("there is no key", index)
            if value == "":
                raise ParseError("there is no value", index)
            if key in metadata:
                raise ParseError("key already in metadata", index)
            metadata[key] = value
        return metadata

    def _parse_connection_head(self, head: str, index: int) -> tuple[str, str]:
        if '-' not in head:
            raise ParseError("there is no '-' in the connection", index)
        if head.startswith('-'):
            raise ParseError("the connection starts with '-'", index)
        if head.endswith('-'):
            raise ParseError("the connection ends with '-'", index)
        before, sep, after = head.partition('-')
        if '-' in before or '-' in after:
            raise ParseError("there is more than one '-'", index)
        return before, after
