from dataclasses import dataclass
from typing import Optional
from enum import Enum

class ZoneType(Enum):
    NORMAL = "normal"
    RESTRICTED = "restricted"
    BLOCKED = "blocked"
    PRIORITY = "priority"

@dataclass
class Zone:
    zone_type: ZoneType
    id: int
    name: str
    coordinates: tuple[int, int]
    is_start: bool
    is_end: bool
    capacity: int = 1
    colour: Optional[str] = None

@dataclass
class Connection:
    zone_a: str
    zone_b: str
    max_link_capacity: int = 1

@dataclass
class Drone:
    id: int
    name: str

@dataclass
class Graph:
    nb_drones: int
    zones: dict[str, Zone]
    connections: list[Connection]
    drones: list[Drone]