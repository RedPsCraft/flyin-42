"""
Script de diagnostic : python debug_graph.py <map_file>
"""
import sys
sys.path.insert(0, '.')
from parse import MapParser, ParseError
import math

def bfs(adj, start, end):
    """BFS simple pour vérifier la connectivité."""
    visited = {start}
    queue = [start]
    while queue:
        node = queue.pop(0)
        if node == end:
            return True
        for nb in adj.get(node, []):
            if nb not in visited:
                visited.add(nb)
                queue.append(nb)
    return False

filepath = sys.argv[1] if len(sys.argv) > 1 else None
if not filepath:
    print("Usage: python debug_graph.py <map_file>")
    sys.exit(1)

parser = MapParser()
graph = parser.parse(filepath)

start = next(z.name for z in graph.zones.values() if z.is_start)
end   = next(z.name for z in graph.zones.values() if z.is_end)

adj = {name: [] for name in graph.zones}
for conn in graph.connections:
    adj[conn.zone_a].append(conn.zone_b)
    adj[conn.zone_b].append(conn.zone_a)

print("=== CONNEXIONS DÉFINIES ===")
for conn in graph.connections:
    print(f"  {conn.zone_a}  <-->  {conn.zone_b}")

print("\n=== VOISINS PAR ZONE ===")
for zone, voisins in adj.items():
    print(f"  {zone}: {voisins if voisins else '(AUCUN VOISIN !)'}")

print(f"\n=== CONNECTIVITÉ start→goal ===")
reachable = bfs(adj, start, end)
print(f"  {start} → {end} : {'✓ ATTEIGNABLE' if reachable else '✗ INACCESSIBLE — connexion manquante !'}")

print(f"\n=== ZONES SANS VOISINS ===")
for zone, voisins in adj.items():
    if not voisins:
        print(f"  ⚠️  '{zone}' est isolée !")