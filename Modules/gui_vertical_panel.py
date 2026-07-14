# gui_vertical_panel.py
import tkinter as tk
from tkinter import ttk, messagebox

class VerticalControlPanel:
    """Vertical Control Panel for simulation parameters"""
    
    def __init__(self, parent, gui):
        self.frame = ttk.LabelFrame(parent, text="Simulation Controls", padding=10)
        
        self.gui = gui
        self.original_width = 200  # Store original width
        self.compact_width = 180   # Reduced width when table is shown
        
        # Title with better styling
        title_frame = ttk.Frame(self.frame)
        title_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        
        title_label = ttk.Label(title_frame, text="CPU Scheduler", 
                               font=('Arial', 14, 'bold'), foreground='#2c3e50')
        title_label.pack()
        
        # --- Algorithm selection dropdown ---
        row = 1
        algo_label_frame = ttk.Frame(self.frame)
        algo_label_frame.grid(row=row, column=0, sticky="ew", pady=(5, 0))
        ttk.Label(algo_label_frame, text="Algorithm:", font=('Arial', 9, 'bold')).pack(side="left")
        
        row += 1
        self.algorithm_var = tk.StringVar(value="FCFS")
        algorithms = ["FCFS", "SJF", "PRIORITY", "RR", "MLQ"]
        self.algorithm_combo = ttk.Combobox(
            self.frame, 
            textvariable=self.algorithm_var,
            values=algorithms,
            state="readonly",
            width=12,
            height=5
        )
        self.algorithm_combo.grid(row=row, column=0, sticky="ew", pady=(0, 10))
        self.algorithm_combo.bind("<<ComboboxSelected>>", self.check_quantum_visibility)
        
        # --- Number of processes dropdown ---
        row += 1
        proc_label_frame = ttk.Frame(self.frame)
        proc_label_frame.grid(row=row, column=0, sticky="ew", pady=(5, 0))
        ttk.Label(proc_label_frame, text="Number of Processes:", font=('Arial', 9, 'bold')).pack(side="left")
        
        row += 1
        self.process_count_var = tk.StringVar(value="5")
        process_counts = [str(i) for i in range(1, 11)]
        self.process_count_combo = ttk.Combobox(
            self.frame,
            textvariable=self.process_count_var,
            values=process_counts,
            state="readonly",
            width=12,
            height=5
        )
        self.process_count_combo.grid(row=row, column=0, sticky="ew", pady=(0, 10))
        
        # --- Quantum time controls ---
        row += 1
        self.quantum_control_frame = ttk.Frame(self.frame)
        self.quantum_control_frame.grid(row=row, column=0, sticky="ew")

        quantum_label_frame = ttk.Frame(self.quantum_control_frame)
        quantum_label_frame.pack(anchor="w", pady=(5, 0))
        ttk.Label(quantum_label_frame, text="Quantum Time:", font=('Arial', 9, 'bold')).pack(side="left")
        
        quantum_input_frame = ttk.Frame(self.quantum_control_frame)
        quantum_input_frame.pack(fill="x", pady=(0, 10))
        
        self.quantum_var = tk.StringVar(value="2")
        self.quantum_spin = ttk.Spinbox(
            quantum_input_frame,
            from_=1,
            to=10,
            textvariable=self.quantum_var,
            width=5
        )
        self.quantum_spin.pack(side="left")
        ttk.Label(quantum_input_frame, text="sec").pack(side="left", padx=(5, 0))
        
        self.check_quantum_visibility()
        
        # --- Control buttons ---
        row += 1 
        button_frame = ttk.Frame(self.frame)
        button_frame.grid(row=row, column=0, sticky="ew", pady=(20, 0))
        
        self.start_button = ttk.Button(
            button_frame,
            text="▶ Start",
            command=self.start_simulation,
            width=10
        )
        self.start_button.pack(pady=2)
        
        self.pause_button = ttk.Button(
            button_frame,
            text="⏸ Pause",
            command=self.pause_simulation,
            width=10,
            state="disabled"
        )
        self.pause_button.pack(pady=2)
        
        self.stop_button = ttk.Button(
            button_frame,
            text="⏹ Stop",
            command=self.stop_simulation,
            width=10,
            state="disabled"
        )
        self.stop_button.pack(pady=2)
        
        self.reset_button = ttk.Button(
            button_frame,
            text="↻ Reset",
            command=self.reset_simulation,
            width=10
        )
        self.reset_button.pack(pady=2)
        
        # Statistics frame
        row += 1
        stats_frame = ttk.LabelFrame(self.frame, text="Statistics", padding=10)
        stats_frame.grid(row=row, column=0, sticky="nsew", pady=(15, 0))
        
        self.stats_text = tk.Text(
            stats_frame,
            height=10,
            width=20,
            font=('Consolas', 8),
            bg='#f9f9f9',
            relief='flat'
        )
        self.stats_text.pack(fill="both", expand=True)
        self.stats_text.insert(tk.END, "No simulation data yet.\n\nStart a simulation to see statistics.")
        self.stats_text.config(state="disabled")
        
        self.frame.grid_rowconfigure(row, weight=1)
        self.frame.grid_columnconfigure(0, weight=1)
    
    def check_quantum_visibility(self, event=None):
        """Show quantum controls only for RR algorithm"""
        if self.algorithm_var.get() == "RR":
            self.quantum_control_frame.grid()
        else:
            self.quantum_control_frame.grid_remove()

    def start_simulation(self):
        """Start the simulation"""
        algorithm = self.algorithm_var.get()
        num_processes = int(self.process_count_var.get()) 
        quantum = int(self.quantum_var.get())
        
        speed = 4.0          
        real_processes = True  # Always use OS processes with random values
        use_custom = False     # Never use custom user input
        
        try:
            self.gui.start_simulation(
                algorithm=algorithm,
                num_processes=num_processes,
                quantum=quantum,
                speed=speed,
                real_processes=real_processes,
                use_custom=use_custom
            )
            
            self.start_button.config(state="disabled")
            self.pause_button.config(state="normal")
            self.stop_button.config(state="normal")
            self.reset_button.config(state="disabled")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start: {str(e)}")
    
    def pause_simulation(self):
        """Pause/Resume the simulation"""
        if self.gui.dispatcher and self.gui.dispatcher.is_running:
            if self.gui.dispatcher.is_paused:
                self.gui.dispatcher.resume_simulation()
                self.pause_button.config(text="⏸ Pause")
            else:
                self.gui.dispatcher.pause_simulation()
                self.pause_button.config(text="▶ Resume")
    
    def stop_simulation(self):
        """Stop the simulation"""
        if self.gui.dispatcher:
            self.gui.dispatcher.stop_simulation()
        
        self.start_button.config(state="normal")
        self.pause_button.config(state="disabled", text="⏸ Pause")
        self.stop_button.config(state="disabled")
        self.reset_button.config(state="normal")
    
    def reset_simulation(self):
        """Reset the simulation"""
        self.gui.reset_simulation()
        
        self.start_button.config(state="normal")
        self.pause_button.config(state="disabled", text="⏸ Pause")
        self.stop_button.config(state="disabled")
    
    def update_statistics(self, stats):
        """Update statistics display"""
        self.stats_text.config(state="normal")
        self.stats_text.delete(1.0, tk.END)
        
        if stats:
            self.stats_text.insert(tk.END, "=== Simulation Statistics ===\n\n")
            for key, value in stats.items():
                if isinstance(value, float):
                    formatted_value = f"{value:.2f}"
                elif isinstance(value, str) and "Time" in key and value.replace('.', '', 1).isdigit():
                    formatted_value = f"{float(value):.2f}"
                else:
                    formatted_value = str(value)
                    
                self.stats_text.insert(tk.END, f"{key}: {formatted_value}\n")
        else:
            self.stats_text.insert(tk.END, "No simulation data yet.\n\nStart a simulation to see statistics.")
        
        self.stats_text.config(state="disabled")