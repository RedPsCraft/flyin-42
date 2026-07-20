from typing import Optional
from dataclasses import dataclass
from graph import Graph, ZoneType

@dataclass
class DroneState:
    drone_id: int
    current_zone: str
    transit_ticks_left: int = 0
    arrived: bool = False

    @property
    def in_transit(self) -> bool:
        return self.transit_ticks_left > 0

class SimulationEngine:
    
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.turn = 0
        self.states: dict[int, DroneState] = {}
        self.paths: dict[int, list[str]] = {}
        
        from pathfinding import Pathfinder
        self.pathfinder = Pathfinder(graph)

        start_zone = next(z.name for z in graph.zones.values() if z.is_start)
        
        for drone in graph.drones:
            self.states[drone.id] = DroneState(
                drone_id=drone.id,
                current_zone=start_zone
            )
    
    def set_paths(self, paths: dict[int, list[str]]) -> None:
        # On s'assure qu'au démarrage, la zone initiale n'est pas en doublon dans la liste de suivi
        cleaned_paths = {}
        for k, v in paths.items():
            p = list(v)
            if p and p[0] == self.states[k].current_zone:
                p.pop(0)
            cleaned_paths[k] = p
        self.paths = cleaned_paths

    def _get_zone_duration(self, zone_name: str) -> int:
        zone = self.graph.zones[zone_name]
        if zone.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1
        
    def step(self) -> list[str]:
        self.turn += 1

        movements: list[str] = []
        zone_incoming: dict[str, int] = {}
        end_zone = next(z.name for z in self.graph.zones.values() if z.is_end)
        
        current_traffic: dict[str, int] = {}
        for z_name, zone in self.graph.zones.items():
            if zone.is_end or zone.is_start:
                continue
            count = sum(1 for s in self.states.values() if s.current_zone == z_name and not s.arrived)
            current_traffic[z_name] = count

        sorted_states = sorted(self.states.items(), key=lambda item: item[0])

        for drone_id, state in sorted_states:
            if state.arrived:
                continue

            if state.in_transit:
                state.transit_ticks_left -= 1
                continue
                
            path = self.paths.get(drone_id, [])
            
            if not path:
                if state.current_zone == end_zone:
                    state.arrived = True
                    continue
                else:
                    # Tente un recalcul depuis la zone actuelle
                    new_path = self.pathfinder.find_path(state.current_zone, end_zone)
                    if new_path:
                        if new_path[0] == state.current_zone:
                            new_path.pop(0)
                        self.paths[drone_id] = new_path
                        path = new_path
                    else:
                        # Si aucun chemin n'est trouvé, le drone attend sur place sans être marqué arrived
                        movements.append(f"D{drone_id}-{state.current_zone}")
                        continue

            if not path:
                movements.append(f"D{drone_id}-{state.current_zone}")
                continue

            next_zone = path[0]

            # Si le chemin cible contient la zone courante en tête
            if next_zone == state.current_zone:
                self.paths[drone_id].pop(0)
                if not self.paths[drone_id]:
                    movements.append(f"D{drone_id}-{state.current_zone}")
                    continue
                next_zone = self.paths[drone_id][0]

            zone = self.graph.zones[next_zone]
            current_count = current_traffic.get(next_zone, 0)
            incoming = zone_incoming.get(next_zone, 0)

            # Si la zone cible est saturée, recalculer une alternative
            if not zone.is_end and (current_count + incoming >= zone.capacity):
                local_blocked = set()
                for z_n, z_obj in self.graph.zones.items():
                    if (current_traffic.get(z_n, 0) + zone_incoming.get(z_n, 0)) >= z_obj.capacity:
                        local_blocked.add(z_n)
                local_blocked.add(next_zone)
                
                alternative_path = self.pathfinder.find_path(
                    state.current_zone, end_zone, 
                    blocked_zones=local_blocked, 
                    zone_traffic=current_traffic
                )
                
                if alternative_path:
                    if alternative_path[0] == state.current_zone:
                        alternative_path.pop(0)
                    
                    if alternative_path:
                        self.paths[drone_id] = list(alternative_path)
                        path = self.paths[drone_id]
                        next_zone = path[0]
                        zone = self.graph.zones[next_zone]
                        current_count = current_traffic.get(next_zone, 0)
                        incoming = zone_incoming.get(next_zone, 0)

            # Déplacement si la capacité le permet
            if current_count + incoming < zone.capacity or zone.is_end:
                if not self.graph.zones[state.current_zone].is_start:
                    if state.current_zone in current_traffic and current_traffic[state.current_zone] > 0:
                        current_traffic[state.current_zone] -= 1
                
                zone_incoming[next_zone] = incoming + 1
                state.current_zone = next_zone
                state.transit_ticks_left = self._get_zone_duration(next_zone) - 1

                if self.paths[drone_id]:
                    self.paths[drone_id].pop(0)
                    
                if zone.is_end:
                    state.arrived = True
                movements.append(f"D{drone_id}-{next_zone}")
            else:
                # Si impossible de bouger ou de dévier, rester sur place
                movements.append(f"D{drone_id}-{state.current_zone}")
                
        return movements
    
    def run(self) -> list[list[str]]:
        all_turns: list[list[str]] = []
        has_active_drones = True
        
        while has_active_drones:
            turn_moves = self.step()
            all_turns.append(turn_moves)
            
            if all(s.arrived for s in self.states.values()):
                has_active_drones = False
                
            if self.turn > 2000:
                print("[FATAL] La simulation a dépassé la limite de 2000 tours.")
                break
                
        return [t for t in all_turns if t]