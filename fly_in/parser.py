from fly_in.errors import ParseError
ZoneLine = tuple[int, str, str, int, int, dict[str, str]]
ConnectionLine = tuple[int, str, str, dict[str, str]]


def parse_file(path: str) -> tuple[int, list[ZoneLine], list[ConnectionLine]]:
    try:
        with open(path, 'r') as map:
            lines = map.readlines()
            nb_drones: int | None = None
            zone_lines: list[ZoneLine] = []
            connection_lines: list[ConnectionLine] = []
            for index, line in enumerate(lines, 1):
                line = line.strip()
                if line == "" or line.startswith('#'):
                    continue
                else:
                    before, sep, after = line.partition(':')
                    if before.lower() == "nb_drones":
                        try:
                            nb_drones = int(after)
                        except ValueError:
                            raise ParseError("nb_drones is not int", index)
                        if nb_drones <= 0:
                            raise ParseError("the number is not a "
                                             "possitive integer", index)
                    elif before.lower() in ("start_hub",
                                            "end_hub", "hub"):
                        first, second = split_metadata(after.strip(), index)
                        name, x, y = parse_zone_fields(first, index)
                        metadata = parse_metadata(second, index)
                        zone_lines.append((index, before, name,
                                           x, y, metadata))
                    elif before.lower() == "connection":
                        first, second = split_metadata(after.strip(), index)
                        metadata = parse_metadata(second, index)
                        zone_a, zone_b = parse_connection_head(first, index)
                        connection_lines.append(
                            (index, zone_a, zone_b, metadata))
                    else:
                        raise ParseError("unrecognised line", index)
        if nb_drones is None:
            raise ParseError("there is no nb_drones")
        return nb_drones, zone_lines, connection_lines
    except OSError as err:
        raise ParseError(f"cannot read file {path!r}: {err}") from err


def split_metadata(text: str, index: int) -> tuple[str, str]:
    if "[" not in text:
        if "]" in text:
            raise ParseError("the metadata doesn't have e '['", index)
        else:
            return text.strip(), ""
    before, bracket, after = text.partition("[")
    if after.endswith("]"):
        after = after[:-1]
    else:
        raise ParseError("the metadata doesn't ends with ']'", index)
    return before.strip(), after


def parse_zone_fields(head: str, index: int) -> tuple[str, int, int]:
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


def parse_metadata(body: str, index: int) -> dict[str, str]:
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


def parse_connection_head(head: str, index: int) -> tuple[str, str]:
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
