"""Zone: a single node in the drone network."""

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
    """One node in the graph, with its cost and capacity rules."""
    def __init__(self, name: str, x: int, y: int,
                 zone_type: ZoneType, color: str | None,
                 max_drones: int, is_start: bool,
                 is_end: bool) -> None:
        """Store the zone's fields exactly as the map file declared them."""
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.color = color
        self.max_drones = max_drones
        self.is_start = is_start
        self.is_end = is_end

    @property
    def is_blocked(self) -> bool:
        """Whether drones are forbidden from entering this zone."""
        return self.zone_type == ZoneType.BLOCKED

    @property
    def entry_cost(self) -> int:
        """Turns needed to move into this zone.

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

    @property
    def capacity(self) -> int | float:
        """Drones that may occupy this zone at once.

        Infinite for the start and end hubs, which the subject exempts
        from capacity limits. max_drones stays a faithful record of
        what the file said.
        """
        if self.is_start or self.is_end:
            return float('inf')
        return self.max_drones
