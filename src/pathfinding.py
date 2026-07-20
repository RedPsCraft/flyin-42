from __future__ import annotations
import heapq
from graph import Graph, ZoneType

class Pathfinder:

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self._adj = self._build_adjacency()
        self._dist_to_end = self._precompute_distances_to_end()

    def _build_adjacency(self) -> dict[str, list[str]]:
        adj: dict[str, list[str]] = {name: [] for name in self.graph.zones}
        for conn in self.graph.connections:
            adj[conn.zone_a].append(conn.zone_b)
            adj[conn.zone_b].append(conn.zone_a)
        return adj

    def _get_zone_duration(self, zone_name: str) -> int:
        zone = self.graph.zones[zone_name]
        return 2 if zone.zone_type == ZoneType.RESTRICTED else 1

    def _precompute_distances_to_end(self) -> dict[str, int]:
        """Calcule la distance réelle minimale depuis chaque zone vers GOAL.
        Si une zone mène à un cul-de-sac (comme MAZE_TRAP1/2), elle conserve 999999.
        """
        end_node = next((z.name for z in self.graph.zones.values() if z.is_end), None)
        if not end_node:
            return {}

        dist: dict[str, int] = {name: 999999 for name in self.graph.zones}
        dist[end_node] = 0
        queue = [end_node]
        
        # Le BFS inversé doit respecter les zones bloquées du graphe
        while queue:
            curr = queue.pop(0)
            for nb in self._adj[curr]:
                if self.graph.zones[nb].zone_type == ZoneType.BLOCKED:
                    continue
                if dist[nb] == 999999:
                    dist[nb] = dist[curr] + 1
                    queue.append(nb)
        return dist

    def _get_link_capacity(self, u: str, v: str) -> int:
        for conn in self.graph.connections:
            if (conn.zone_a == u and conn.zone_b == v) or (conn.zone_a == v and conn.zone_b == u):
                return conn.max_link_capacity
        return 1

    def find_all_paths(self) -> dict[int, list[str]]:
        paths: dict[int, list[str]] = {}
        
        zone_occupation: dict[tuple[str, int], int] = {}
        link_occupation: dict[tuple[tuple[str, str], int], int] = {}

        start = next(z.name for z in self.graph.zones.values() if z.is_start)
        end = next(z.name for z in self.graph.zones.values() if z.is_end)

        for drone in self.graph.drones:
            chosen_path = None
            
            for t_start in range(2000):
                queue = [(self._dist_to_end.get(start, 0), t_start, start, [start] * t_start)]
                visited_states = set()
                found = False

                while queue:
                    f_score, t, u, path = heapq.heappop(queue)

                    if u == end:
                        chosen_path = path + [u]
                        found = True
                        break

                    state_key = (u, t)
                    if state_key in visited_states:
                        continue
                    visited_states.add(state_key)

                    for v in self._adj[u]:
                        v_zone = self.graph.zones[v]
                        if v_zone.zone_type == ZoneType.BLOCKED:
                            continue

                        # Sécurité : ignorer les zones isolées/inaccessibles à GOAL
                        if self._dist_to_end.get(v, 999999) >= 999999 and not v_zone.is_end:
                            continue

                        dur = self._get_zone_duration(v)

                        link_key = tuple(sorted((u, v)))
                        if link_occupation.get((link_key, t), 0) >= self._get_link_capacity(u, v):
                            continue

                        if not v_zone.is_end:
                            space_available = True
                            for step_t in range(t, t + dur):
                                if zone_occupation.get((v, step_t), 0) >= v_zone.capacity:
                                    space_available = False
                                    break
                            if not space_available:
                                continue

                        arrival_t = t + dur
                        g_score = arrival_t
                        h_score = self._dist_to_end.get(v, 999999)
                        
                        if v_zone.zone_type == ZoneType.PRIORITY:
                            h_score -= 2
                            
                        heapq.heappush(queue, (g_score + h_score, arrival_t, v, path + [v]))

                if found:
                    break

            if chosen_path:
                paths[drone.id] = chosen_path
                curr_t = 0
                u = start
                for v in chosen_path:
                    if u == v:
                        zone_occupation[(u, curr_t)] = zone_occupation.get((u, curr_t), 0) + 1
                        curr_t += 1
                    else:
                        dur = self._get_zone_duration(v)
                        link_key = tuple(sorted((u, v)))
                        link_occupation[(link_key, curr_t)] = link_occupation.get((link_key, curr_t), 0) + 1
                        
                        for step_t in range(curr_t, curr_t + dur):
                            zone_occupation[(v, step_t)] = zone_occupation.get((v, step_t), 0) + 1
                        
                        curr_t += dur
                        u = v
            else:
                paths[drone.id] = self.find_path(start, end, set())

        return paths

    def find_path(self, start: str, end: str, blocked_zones: set[str], zone_traffic: dict = None) -> list[str]:
        counter = 0
        queue = [(0, counter, start, [start])]
        vis = set()
        
        while queue:
            t, _, n, p = heapq.heappop(queue)
            
            if n == end: 
                return p
                
            state_key = n
            if state_key in vis: 
                continue
            vis.add(state_key)

            for nb in self._adj[n]:
                if nb in blocked_zones:
                    continue
                if self.graph.zones[nb].zone_type == ZoneType.BLOCKED:
                    continue
                
                # Interdire d'aller dans un cul-de-sac connu sans issue
                if self._dist_to_end.get(nb, 999999) >= 999999 and not self.graph.zones[nb].is_end:
                    continue

                counter += 1
                heapq.heappush(queue, (t + self._get_zone_duration(nb), counter, nb, p + [nb]))
                
        return []