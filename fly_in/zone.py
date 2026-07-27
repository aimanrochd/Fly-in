from enum import Enum


class ZoneType(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    def __init__(self, name: str, x: int, y: int,
                 zone_type: ZoneType, color: str | None,
                 max_drones: int, is_start: bool,
                 is_end: bool) -> None:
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
        return self.zone_type == ZoneType.BLOCKED

    @property
    def entry_cost(self) -> int:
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
        if self.is_start or self.is_end:
            return float('inf')
        return self.max_drones
