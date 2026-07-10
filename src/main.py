"""Entry point of the Fly-in drone routing simulation.

Usage:
    python main.py                # opens an interactive map selector
    python main.py <map_file>     # runs directly on the given map
"""

import sys
from typing import Optional

from parse import MapParser, ParseError
from pathfinding import Pathfinder
from simulation import SimulationEngine

from gui import DroneGUI


def select_map_interactively(maps_dir: str = "maps") -> Optional[str]:
    """Open the graphical map selector and return the chosen path.

    Args:
        maps_dir: Root directory to scan for map files (searched
            recursively, including sub-directories).

    Returns:
        The path of the map chosen by the user, or ``None`` if the
        selector window was closed without a selection.
    """
    from map_selector import MapSelector

    selector = MapSelector(maps_dir)
    return selector.run()


def main() -> None:
    """Parse a map, compute drone paths, run the simulation, display it."""
    if len(sys.argv) > 2:
        print("Usage: python main.py [map_file]")
        sys.exit(1)

    if len(sys.argv) == 2:
        filepath = sys.argv[1]
    else:
        filepath = select_map_interactively()
        if not filepath:
            print("Aucune carte sélectionnée. Fermeture.")
            sys.exit(0)

    try:
        parser = MapParser()
        graph = parser.parse(filepath)
    except ParseError as e:
        print(f"Parse error: {e}")
        sys.exit(1)
    except FileNotFoundError:
        print(f"File not found: {filepath}")
        sys.exit(1)

    from drone import Drone
    graph.drones = [
        Drone(id=i, name=f"D{i}") for i in range(1, graph.nb_drones + 1)
    ]

    pathfinder = Pathfinder(graph)
    paths = pathfinder.find_all_paths()

    engine = SimulationEngine(graph)
    engine.set_paths(paths)
    turns = engine.run()

    print("\n Ouverture de l'interface graphique")
    gui = DroneGUI(graph, turns)
    gui.run()


if __name__ == "__main__":
    main()