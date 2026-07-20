"""Zone: a single node in the drone network."""

from enum import Enum


class ZoneType(Enum):
    """The four allowed zone types."""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


_ENTRY_COST: dict[ZoneType, int] = {
    ZoneType.NORMAL: 1,
    ZoneType.PRIORITY: 1,
    ZoneType.RESTRICTED: 2,
}


class Zone:
    """one node in the graph."""

    def __init__(self, name: str, x: int, y: int,
                 zone_type: ZoneType = ZoneType.NORMAL,
                 color: str | None = None, max_drones: int = 1,
                 is_start: bool = False, is_end: bool = False) -> None:

        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.color = color
        self.max_drones = max_drones
        self.is_start = is_start
        self.is_end = is_end

    @property
    def entry_cost(self) -> int:
        """Turns needed to move into this zone (used by pathfinding)."""
        return _ENTRY_COST.get(self.zone_type, 1_000_000)
