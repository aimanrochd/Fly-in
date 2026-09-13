from enum import Enum


class ZoneType(Enum):
    """The four zone types allowed in a map file.

    An enum rather than plain strings so an invalid value raises the
    moment it is converted, inside the parser, with the line number
    still in scope.
    """
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    """One node in the graph, with its cost and capacity rules.

    Attributes:
        name: The zone's unique name.
        x: X coordinate, as declared in the map file.
        y: Y coordinate, as declared in the map file.
        zone_type: The zone's type, which determines entry cost and
            whether it is blocked.
        color: Display color from the map file, or None if unset.
        max_drones: Declared capacity, before the start/end hub
            override applied in capacity().
        is_start: Whether this zone is the start hub.
        is_end: Whether this zone is the end hub.
    """
    def __init__(self, name: str, x: int, y: int,
                 zone_type: ZoneType, color: str | None,
                 max_drones: int, is_start: bool,
                 is_end: bool) -> None:
        """Store the zone's fields exactly as the map file declared them.

        Args:
            name: The zone's unique name.
            x: X coordinate.
            y: Y coordinate.
            zone_type: The zone's type.
            color: Display color, or None if unset.
            max_drones: Declared capacity.
            is_start: Whether this zone is the start hub.
            is_end: Whether this zone is the end hub.
        """
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.color = color
        self.max_drones = max_drones
        self.is_start = is_start
        self.is_end = is_end

    def is_blocked(self) -> bool:
        """Whether drones are forbidden from entering this zone.

        Returns:
            True if the zone type is BLOCKED.
        """
        return self.zone_type == ZoneType.BLOCKED

    def entry_cost(self) -> int:
        """Turns needed to move into this zone.

        Returns:
            1 for normal and priority zones, 2 for restricted zones.

        Raises:
            ValueError: For a blocked zone. The subject calls a path
                through one invalid rather than expensive, so callers
                must check is_blocked first; a large sentinel cost
                would let a pathfinder route through it.
        """
        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        elif self.zone_type == ZoneType.NORMAL:
            return 1
        elif self.zone_type == ZoneType.PRIORITY:
            return 1
        else:
            raise ValueError("blocked zones cannot be entered")

    def capacity(self) -> int | float:
        """Drones that may occupy this zone at once.

        Infinite for the start and end hubs, which the subject exempts
        from capacity limits. max_drones stays a faithful record of
        what the file said.

        Returns:
            max_drones, or float('inf') for the start and end hubs.
        """
        if self.is_start or self.is_end:
            return float('inf')
        return self.max_drones
