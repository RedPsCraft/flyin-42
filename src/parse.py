from graph import Graph, Zone, Connection, ZoneType
from pathlib import Path

class ParseError(Exception):
    def __init__(self, line_number: int, message: str) -> None:
        self.line_number = line_number
        self.message = message
        super().__init__(f"Line {line_number}: {message}")
    
class MapParser:

    def _parse_zone(self, tokens: list, zones: dict, line_no: int, is_start: bool = False, is_end: bool = False) -> Zone:
        if len(tokens) < 3:
            raise ParseError(line_no, "Zone needs at least name, x and y.")
        name = tokens[0]
        x = int(tokens[1])
        y = int(tokens[2])
        zone_type = ZoneType.NORMAL
        capacity = 1
        colour = None
        
        for token in tokens[3:]:
            clean_token = token.strip("[], ")
            if not clean_token:
                continue
            key, _, val = clean_token.partition("=")
            key = key.strip()
            val = val.strip()
            if key == "zone":
                if val == "restricted":
                    zone_type = ZoneType.RESTRICTED
                elif val == "blocked":
                    zone_type = ZoneType.BLOCKED
                elif val == "priority":
                    zone_type = ZoneType.PRIORITY
            elif key == "max_drones":
                capacity = int(val)
            elif key == "color":
                colour = val
                
        return Zone(name=name, id=len(zones), coordinates=(x, y), zone_type=zone_type, is_start=is_start, is_end=is_end, capacity=capacity, colour=colour)
    
    def parse(self, filepath: str) -> Graph:
        path = Path(filepath)
        lines = path.read_text(encoding="utf-8").splitlines()

        cleaned = []
        for i, line in enumerate(lines, start=1):
            clean = line.split("#")[0].strip()
            if clean:
                cleaned.append((i, clean))
        
        if not cleaned:
            raise ParseError(0, "Empty file.")
        
        line_no, first_line = cleaned[0]
        keyword, _, value = first_line.partition(":")
        if keyword.strip().lower() != "nb_drones":
            raise ParseError(line_no, "First line MUST be drone numbers.")
        nb_drones = int(value.strip())

        zones: dict[str, Zone] = {}
        connections: list[Connection] = []

        for line_no, line in cleaned[1:]:
            keyword, _, rest = line.partition(":")
            keyword = keyword.strip().lower()
            tokens = rest.strip().split()
            
            if not tokens:
                continue
            if keyword in ("hub", "start_hub", "end_hub"):
                is_start = (keyword == "start_hub")
                is_end = (keyword == "end_hub")
                zone = self._parse_zone(tokens, zones, line_no, is_start=is_start, is_end=is_end)
                zones[zone.name] = zone
            
            elif keyword == "connection":
                parts = tokens[0].split("-")
                if len(parts) < 2:
                    raise ParseError(line_no, "Format de connexion invalide. Attendu: zoneA-zoneB")
                    
                zone_a = parts[0]
                zone_b = parts[1]
                
                if zone_a not in zones:
                    raise ParseError(line_no, f"Unknown zone '{zone_a}'.")
                if zone_b not in zones:
                    raise ParseError(line_no, f"Unknown zone '{zone_b}'.")
                
                max_link_capacity = 1
                
                for token in tokens[1:]:
                    clean_token = token.strip("[], ")
                    if not clean_token:
                        continue
                    key, _, val = clean_token.partition("=")
                    if key.strip() == "max_link_capacity":
                        max_link_capacity = int(val.strip())
                
                conn = Connection(zone_a=zone_a, zone_b=zone_b, max_link_capacity=max_link_capacity)
                connections.append(conn)
            else:
                raise ParseError(line_no, "Unrecognised keyword.")
                
        if not any(z.is_start for z in zones.values()):
            raise ParseError(0, "Missing start_hub.")
        if not any(z.is_end for z in zones.values()):
            raise ParseError(0, "Missing end_hub.")
            
        return Graph(nb_drones=nb_drones, zones=zones, connections=connections, drones=[])