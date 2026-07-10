import tkinter as tk
from graph import Graph

class DroneGUI:
    def __init__(self, graph: Graph, all_turns: list[list[str]]) -> None:
        self.graph = graph
        self.all_turns = all_turns
        self.current_turn_index = 0
        self.state = "idle"
        
        self.zoom_factor = 1.0
        
        self.total_drones_count = len(self.graph.drones)
        self.total_steps = 25   
        self.frame_delay = 10       
        self.next_turn_delay = 100
        
        self.root = tk.Tk()
        self.root.title("🛸 Fly-in : High-Performance Drone Control Center")
        self.root.configure(bg="#1a1c24")
        
        try:
            self.root.state('zoomed')
        except tk.TclError:
            try:
                self.root.wm_attributes('-zoomed', True)
            except tk.TclError:
                self.root.geometry("1200x888")
        
        self.control_frame = tk.Frame(self.root, bg="#1a1c24")
        self.control_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=15)
        
        self.canvas = tk.Canvas(self.root, bg="#111319", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        self.root.update()
        self.width = self.canvas.winfo_width()
        self.height = self.canvas.winfo_height()
        
        self.padding = 70
        self._calculate_scale()
        
        self.drone_current_hub: dict[str, str] = {}
        self.zone_text_ids: dict[str, int] = {}
        self.drone_shapes: dict[str, int] = {}
        self.drone_text_ids: dict[str, int] = {}
        
        self.start_zone = next(z for z in self.graph.zones.values() if z.is_start)
        
        self._draw_grid()
        self._draw_connections()
        self._draw_zones()
        
        self._init_persistent_drones()
        self._update_hub_counters()
        
        self._create_controls()
        self._update_ui_elements()
        
        self._setup_camera_bindings()

    def _calculate_scale(self) -> None:
        coords = [z.coordinates for z in self.graph.zones.values()]
        if not coords:
            self.scale_x, self.scale_y = 1.0, 1.0
            self.min_x, self.min_y = 0, 0
            return
            
        xs = [c[0] for c in coords]
        ys = [c[1] for c in coords]
        
        self.min_x, self.max_x = min(xs), max(xs)
        self.min_y, self.max_y = min(ys), max(ys)
        
        range_x = self.max_x - self.min_x
        range_y = self.max_y - self.min_y
        
        self.scale_x = (self.width - 2 * self.padding) / range_x if range_x > 0 else 1.0
        self.scale_y = (self.height - 2 * self.padding) / range_y if range_y > 0 else 1.0

    def _get_canvas_coords(self, x: int, y: int) -> tuple[float, float]:
        cx = self.padding + (x - self.min_x) * self.scale_x
        cy = self.height - (self.padding + (y - self.min_y) * self.scale_y)
        return cx, cy

    def _setup_camera_bindings(self) -> None:
        self.canvas.bind("<ButtonPress-1>", self._pan_start)
        self.canvas.bind("<B1-Motion>", self._pan_move)
        self.canvas.bind("<MouseWheel>", self._zoom)          
        self.canvas.bind("<Button-4>", lambda e: self._zoom_linux(1))   
        self.canvas.bind("<Button-5>", lambda e: self._zoom_linux(-1))  

    def _pan_start(self, event: tk.Event) -> None:
        self.canvas.scan_mark(event.x, event.y)

    def _pan_move(self, event: tk.Event) -> None:
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _zoom(self, event: tk.Event) -> None:
        factor = 1.1 if event.delta > 0 else 0.9
        self._apply_zoom(factor, event.x, event.y)

    def _zoom_linux(self, direction: int) -> None:
        factor = 1.1 if direction > 0 else 0.9
        self._apply_zoom(factor, self.width // 2, self.height // 2)

    def _apply_zoom(self, factor: float, cx: float, cy: float) -> None:
        if (self.zoom_factor > 4.0 and factor > 1.0) or (self.zoom_factor < 0.2 and factor < 1.0):
            return
        self.zoom_factor *= factor
        self.canvas.scale("all", cx, cy, factor, factor)

    def _draw_grid(self) -> None:
        if self.total_drones_count > 500: return 
        for x in range(0, self.width * 2, 50): 
            self.canvas.create_line(x, -self.height, x, self.height * 2, fill="#191b22", width=1)
        for y in range(-self.height, self.height * 2, 50):
            self.canvas.create_line(-self.width, y, self.width * 2, y, fill="#191b22", width=1)

    def _draw_connections(self) -> None:
        for conn in self.graph.connections:
            zone_a = self.graph.zones[conn.zone_a]
            zone_b = self.graph.zones[conn.zone_b]
            x1, y1 = self._get_canvas_coords(*zone_a.coordinates)
            x2, y2 = self._get_canvas_coords(*zone_b.coordinates)
            self.canvas.create_line(x1, y1, x2, y2, fill="#2c313d", width=3)

    def _draw_zones(self) -> None:
        r = 24  
        for zone in self.graph.zones.values():
            x, y = self._get_canvas_coords(*zone.coordinates)
            
            color = "#2575fc" 
            if zone.is_start: color = "#2ecc71" 
            elif zone.is_end: color = "#f1c40f"  
            elif zone.zone_type.value == "restricted": color = "#9b59b6" 
            elif zone.zone_type.value == "priority": color = "#1abc9c" 
            elif zone.zone_type.value == "blocked": color = "#e74c3c" 
                
            if zone.colour:
                color = zone.colour

            self.canvas.create_oval(x - r - 4, y - r - 4, x + r + 4, y + r + 4, fill="", outline="#1d212b", width=2)
            self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="#ffffff", width=2)
            self.canvas.create_text(x, y + r + 16, text=zone.name.upper(), fill="#8a99ad", font=("Consolas", 10, "bold"))
            
            text_color = "#111319" if color in ["white", "yellow", "#f1c40f"] else "#ffffff"
            t_id = self.canvas.create_text(x, y, text="0", fill=text_color, font=("Consolas", 12, "bold"))
            self.zone_text_ids[zone.name] = t_id

    def _init_persistent_drones(self) -> None:
        start_coords = self._get_canvas_coords(*self.start_zone.coordinates)
        r_drone = 11 
        
        for i, drone in enumerate(self.graph.drones):
            self.drone_current_hub[drone.name] = self.start_zone.name
            
            c_id = self.canvas.create_oval(
                start_coords[0] - r_drone, start_coords[1] - r_drone,
                start_coords[0] + r_drone, start_coords[1] + r_drone,
                fill="#ff5722", outline="#ffffff", width=2, state="hidden"
            )
            self.drone_shapes[drone.name] = c_id
            
            if self.total_drones_count <= 200:
                drone_digit = "".join(filter(str.isdigit, drone.name)) or drone.name
                t_id = self.canvas.create_text(
                    start_coords[0], start_coords[1],
                    text=drone_digit, fill="#ffffff", font=("Consolas", 9, "bold"), state="hidden"
                )
                self.drone_text_ids[drone.name] = t_id

    def _update_hub_counters(self) -> None:
        counts = {zone_name: 0 for zone_name in self.graph.zones}
        for zone_name in self.drone_current_hub.values():
            if zone_name in counts:
                counts[zone_name] += 1
        
        for zone_name, count in counts.items():
            t_id = self.zone_text_ids.get(zone_name)
            if t_id is not None:
                self.canvas.itemconfig(t_id, text=str(count))

    def _create_controls(self) -> None:
        self.turn_label = tk.Label(self.control_frame, text="Tour : 0 / 0", bg="#1a1c24", fg="#ffffff", font=("Consolas", 12, "bold"))
        self.turn_label.pack(side=tk.LEFT, padx=25)

        btn_opts = {"width": 12, "fg": "white", "font": ("Consolas", 10, "bold"), "bd": 0, "cursor": "hand2"}

        self.play_button = tk.Button(self.control_frame, text="▶ PLAY", bg="#2ecc71", command=self.play, **btn_opts)
        self.play_button.pack(side=tk.LEFT, padx=5)

        self.pause_button = tk.Button(self.control_frame, text="⏸ PAUSE", bg="#e67e22", command=self.pause, **btn_opts)
        self.pause_button.pack(side=tk.LEFT, padx=5)

        self.step_button = tk.Button(self.control_frame, text="⏭ STEP", bg="#3498db", command=self.step, **btn_opts)
        self.step_button.pack(side=tk.LEFT, padx=5)

        self.replay_button = tk.Button(self.control_frame, text="↩ REPLAY", bg="#9b59b6", command=self.replay, **btn_opts)
        self.replay_button.pack(side=tk.LEFT, padx=5)

    def _update_ui_elements(self) -> None:
        total_turns = len(self.all_turns)
        if self.current_turn_index >= total_turns:
            self.turn_label.config(text=f"Simulation Terminée ! ({total_turns} tours)")
            self.play_button.config(state=tk.DISABLED, bg="#2c3e50")
            self.step_button.config(state=tk.DISABLED, bg="#2c3e50")
            self.pause_button.config(state=tk.DISABLED, bg="#2c3e50")
            return

        self.turn_label.config(text=f"Tour : {self.current_turn_index + 1} / {total_turns} | Mode: VISUALISATION COMPLÈTE")
        
        if self.state == "playing":
            self.play_button.config(state=tk.DISABLED, bg="#2c3e50")
            self.step_button.config(state=tk.DISABLED, bg="#2c3e50")
            self.pause_button.config(state=tk.NORMAL)
        elif self.state in ["paused", "idle"]:
            self.play_button.config(state=tk.NORMAL, bg="#2ecc71")
            self.step_button.config(state=tk.NORMAL, bg="#3498db")
            self.pause_button.config(state=tk.DISABLED, bg="#2c3e50")

    def play(self) -> None:
        if self.current_turn_index < len(self.all_turns):
            self.state = "playing"
            self._update_ui_elements()
            self._animate_turn(self.current_turn_index)

    def pause(self) -> None:
        self.state = "paused"
        self._update_ui_elements()

    def step(self) -> None:
        if self.current_turn_index < len(self.all_turns) and self.state != "playing":
            self.state = "playing" 
            self._update_ui_elements()
            self._animate_turn(self.current_turn_index, single_step=True)

    def replay(self) -> None:
        self.state = "idle"
        self.current_turn_index = 0
        start_coords = self._get_canvas_coords(*self.start_zone.coordinates)
        r_drone = 11
        for drone_name in self.graph.drones:
            name = drone_name.name
            self.drone_current_hub[name] = self.start_zone.name
            
            c_id = self.drone_shapes.get(name)
            t_id = self.drone_text_ids.get(name)
            if c_id:
                self.canvas.coords(c_id, start_coords[0] - r_drone, start_coords[1] - r_drone, start_coords[0] + r_drone, start_coords[1] + r_drone)
                self.canvas.itemconfig(c_id, state="hidden") # Cacher au reset
            if t_id:
                self.canvas.coords(t_id, start_coords[0], start_coords[1])
                self.canvas.itemconfig(t_id, state="hidden")
                
        self._update_hub_counters()
        self._update_ui_elements()
        self.play()

    def _animate_turn(self, turn_index: int, single_step: bool = False) -> None:
        if self.state == "paused":
            return

        if turn_index >= len(self.all_turns):
            self.state = "idle"
            self._update_ui_elements()
            return

        movements = self.all_turns[turn_index]
        interpolations: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {}
        has_real_movement = False
        
        for move in movements:
            drone_name, _, zone_name = move.partition("-")
            
            if zone_name in self.graph.zones:
                current_hub_name = self.drone_current_hub.get(drone_name, self.start_zone.name)
                
                c_id = self.drone_shapes.get(drone_name)
                t_id = self.drone_text_ids.get(drone_name)
                
                if c_id:
                    coords = self.canvas.coords(c_id)
                    if coords:
                        start_coords = ((coords[0] + coords[2]) / 2, (coords[1] + coords[3]) / 2)
                    else:
                        start_zone = self.graph.zones[current_hub_name]
                        start_coords = self._get_canvas_coords(*start_zone.coordinates)
                else:
                    start_zone = self.graph.zones[current_hub_name]
                    start_coords = self._get_canvas_coords(*start_zone.coordinates)
                
                hub_target_id = self.zone_text_ids.get(zone_name)
                if hub_target_id:
                    target_coords = self.canvas.coords(hub_target_id)
                else:
                    target_zone = self.graph.zones[zone_name]
                    target_coords = self._get_canvas_coords(*target_zone.coordinates)
                
                if drone_name in self.drone_shapes:
                    drone_id_num = sum(ord(char) for char in drone_name)
                    offset_x = (drone_id_num % 5 - 2) * 4 * self.zoom_factor
                    offset_y = ((drone_id_num // 5) % 5 - 2) * 4 * self.zoom_factor
                    target_coords = (target_coords[0] + offset_x, target_coords[1] + offset_y)

                    if abs(start_coords[0] - target_coords[0]) > 0.1 or abs(start_coords[1] - target_coords[1]) > 0.1:
                        interpolations[drone_name] = (start_coords, target_coords)
                        has_real_movement = True
                        
                        self.canvas.itemconfig(c_id, state="normal")
                        if t_id:
                            self.canvas.itemconfig(t_id, state="normal")
                
                self.drone_current_hub[drone_name] = zone_name

        self._update_hub_counters()

        if not has_real_movement:
            self.current_turn_index += 1
            self._update_ui_elements()
            if single_step:
                self.state = "paused"
                self._update_ui_elements()
            else:
                self.root.after(self.next_turn_delay, lambda: self._animate_turn(self.current_turn_index, single_step))
            return
        self._interpolate_movement(interpolations, 0, self.total_steps, turn_index, single_step)

    def _interpolate_movement(self, interpolations: dict[str, tuple[tuple[float, float], tuple[float, float]]], current_step: int, total_steps: int, turn_index: int, single_step: bool) -> None:
        if self.state == "paused":
            return
        if current_step >= total_steps:
            for drone_name in interpolations.keys():
                c_id = self.drone_shapes.get(drone_name)
                t_id = self.drone_text_ids.get(drone_name)
                if c_id:
                    self.canvas.itemconfig(c_id, state="hidden")
                if t_id:
                    self.canvas.itemconfig(t_id, state="hidden")

            self._update_hub_counters()
            self.current_turn_index += 1
            self._update_ui_elements()
            
            if single_step:
                self.state = "paused"
                self._update_ui_elements()
            else:
                self.root.after(self.next_turn_delay, lambda: self._animate_turn(self.current_turn_index, single_step))
            return

        t = (current_step + 1) / total_steps

        for drone_name, (start, target) in interpolations.items():
            c_id = self.drone_shapes.get(drone_name)
            t_id = self.drone_text_ids.get(drone_name)
            if c_id:
                curr_x = start[0] + (target[0] - start[0]) * t
                curr_y = start[1] + (target[1] - start[1]) * t
                r_drone = 11 * self.zoom_factor
                self.canvas.coords(c_id, curr_x - r_drone, curr_y - r_drone, curr_x + r_drone, curr_y + r_drone)
                if t_id:
                    self.canvas.coords(t_id, curr_x, curr_y)

        self.root.after(self.frame_delay, lambda: self._interpolate_movement(interpolations, current_step + 1, total_steps, turn_index, single_step))

    def run(self) -> None:
        self.root.mainloop()