import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import time
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import queue
import random
import os
import psutil
import json
import numpy as np
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import tempfile

# Import GUI components
# from gui_custom_processsing import CustomProcessInputWidget
from .gui_process_table import ProcessTableWidget
from .gui_event_log import EventLogWidget
from .gui_gantt_chart import GanttChartWidget
from .gui_performance_graph import PerformanceGraphsWidget
from .gui_process_simulation import ProcessSimulationWidget
from .gui_vertical_panel import VerticalControlPanel

# Import our modules
from .scheduler import CPUScheduler
from .dispatcher import Dispatcher
from .PCB import PCB


class CPUSchedulingGUI:
    
    def __init__(self, root):
        self.root = root
        self.root.title("CPU Scheduling Simulator - OS System Mode")
        self.root.geometry("1600x1000")
        
        # Set window background color
        self.root.configure(bg='#f0f0f0')
        
        # Initialize simulation components
        self.scheduler = None
        self.dispatcher = None
        self.process_generator = None
        self.processes = []  # Store PCB objects for easy access
        self.custom_processes = None  # Not used anymore
        
        # ============================================
        # MANUAL SIZE CONFIGURATION - EDIT THESE VALUES!
        # ============================================
        self.sizes = {
            # Control Panel (left sidebar)
            'control_panel': {'width': 200, 'height': 900},
            
            # Top row widgets
            'process_simulation': {'width': 600, 'height': 300},  # Left top
            'performance_graphs': {'width': 400, 'height': 300},  # Right top
            
            # Middle row widgets
            'gantt_chart': {'width': 700, 'height': 200},  # Left middle
            'event_log': {'width': 400, 'height': 200},    # Right middle
            
            # Bottom widget
            'process_table': {'width': 1100, 'height': 250},  # Full width bottom
            
            # Custom input (same as process table when shown)
            'custom_input': {'width': 1100, 'height': 250}
        }
        # ============================================
        # END OF MANUAL SIZE CONFIGURATION
        # ============================================
        
        # Create main container
        self.main_frame = ttk.Frame(root)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Create control panel on left with MANUAL SIZE
        self.control_panel = VerticalControlPanel(self.main_frame, self)
        self.control_panel.frame.pack(side="left", fill="y", padx=(0, 10))
        # Set initial width but allow it to resize
        self.control_panel.frame.config(width=self.sizes['control_panel']['width'])
        
        # Create main content area on right
        self.content_frame = ttk.Frame(self.main_frame)
        self.content_frame.pack(side="right", fill="both", expand=True)
        
        # Configure content frame grid (3 rows, 2 columns)
        self.content_frame.grid_rowconfigure(0, weight=1)   # Top row
        self.content_frame.grid_rowconfigure(1, weight=2)   # Middle row (larger)
        self.content_frame.grid_rowconfigure(2, weight=1)   # Bottom row
        
        self.content_frame.grid_columnconfigure(0, weight=2)  # Left column (wider)
        self.content_frame.grid_columnconfigure(1, weight=1)  # Right column (narrower)
        
        # Widget 1: Process Visualization (Top Left)
        self.process_simulation = ProcessSimulationWidget(self.content_frame)
        self.process_simulation.frame.grid(
            row=0, column=0, 
            sticky="nsew", 
            padx=(0, 5), pady=(0, 5)
        )
        self.process_simulation.frame.config(
            width=self.sizes['process_simulation']['width'],
            height=self.sizes['process_simulation']['height']
        )
        self.process_simulation.frame.grid_propagate(False)
        
        # Widget 2: Performance Graphs (Top Right)
        self.performance_graphs = PerformanceGraphsWidget(self.content_frame, self)
        self.performance_graphs.frame.grid(
            row=0, column=1, 
            sticky="nsew", 
            padx=(5, 0), pady=(0, 5)
        )
        self.performance_graphs.frame.config(
            width=self.sizes['performance_graphs']['width'],
            height=self.sizes['performance_graphs']['height']
        )
        self.performance_graphs.frame.grid_propagate(False)
        
        # Widget 3: Gantt Chart (Middle Left)
        self.gantt_chart = GanttChartWidget(self.content_frame, self)
        self.gantt_chart.frame.grid(
            row=1, column=0, 
            sticky="nsew", 
            padx=(0, 5), pady=(0, 5)
        )
        self.gantt_chart.frame.config(
            width=self.sizes['gantt_chart']['width'],
            height=self.sizes['gantt_chart']['height']
        )
        self.gantt_chart.frame.grid_propagate(False)
        
        # Widget 4: Event Log (Middle Right)
        self.event_log = EventLogWidget(self.content_frame)
        self.event_log.frame.grid(
            row=1, column=1, 
            sticky="nsew", 
            padx=(5, 0), pady=(0, 5)
        )
        self.event_log.frame.config(
            width=self.sizes['event_log']['width'],
            height=self.sizes['event_log']['height']
        )
        self.event_log.frame.grid_propagate(False)
        
        # Widget 5: Process Table (Bottom - Full width)
        self.process_table = ProcessTableWidget(self.content_frame)
        self.process_table.frame.grid(
            row=2, column=0, columnspan=2, 
            sticky="nsew", 
            pady=(0, 0)
        )
        self.process_table.frame.config(
            width=self.sizes['process_table']['width'],
            height=self.sizes['process_table']['height']
        )
        self.process_table.frame.grid_propagate(False)
        
        # Widget 6: Custom Process Input (Initially hidden - NOT USED)
        # self.custom_input = CustomProcessInputWidget(self.content_frame, self)
        # self.custom_input.frame.grid(
        #     row=2, column=0, columnspan=2, 
        #     sticky="nsew", 
        #     pady=(0, 0)
        # )
        # self.custom_input.frame.config(
        #     width=self.sizes['custom_input']['width'],
        #     height=self.sizes['custom_input']['height']
        # )
        # self.custom_input.frame.grid_propagate(False)
        # self.custom_input.frame.grid_remove()  # Always hidden
        
        # Event queue for thread-safe GUI updates
        self.event_queue = queue.Queue()
        
        # Start periodic GUI update
        self.update_gui()
        
        # Add initial log message
        self.event_log.log_event("SYSTEM", "CPU Scheduling Simulator initialized (OS System Mode)")
        self.event_log.log_event("INFO", "All processes use random OS values")
    
    def get_real_os_processes(self, num_processes):
        """Get real OS processes for simulation - ALWAYS RANDOM VALUES"""
        processes = []
        
        # Define color palette for process visualization
        colors = ['#3498db', '#2ecc71', '#e74c3c', '#f39c12', '#9b59b6', 
                  '#1abc9c', '#d35400', '#c0392b', '#8e44ad', '#27ae60',
                  '#16a085', '#8e44ad', '#2c3e50', '#f1c40f', '#e67e22']
        
        # Get real processes from OS
        all_processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                if proc.info['cpu_percent'] > 0 or proc.info['memory_percent'] > 0:
                    all_processes.append(proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        # Limit to requested number or available processes
        num_to_use = min(num_processes, len(all_processes))
        
        for i in range(num_to_use):
            proc = all_processes[i]
            proc_info = proc.info
            
            process_id = f"P{i+1}"
            # ALWAYS RANDOM VALUES
            arrival_time = round(random.uniform(0, 5), 1)
            burst_time = random.randint(2, 10)
            priority = random.randint(1, 10)
            color = colors[i % len(colors)]
            
            pcb = PCB(
                process_id=process_id,
                arrival_time=arrival_time,
                burst_time=burst_time,
                priority=priority
            )
            
            pcb.os_pid = proc.pid
            pcb.os_name = proc_info.get('name', 'Unknown')
            pcb.os_cpu_percent = proc_info.get('cpu_percent', 0)
            pcb.os_memory_percent = proc_info.get('memory_percent', 0)
            pcb.color = color
            pcb.update_state(PCB.STATE_NEW)
            
            processes.append(pcb)
        
        return processes
    
    def start_simulation(self, algorithm, num_processes, quantum, speed, real_processes=True, use_custom=False): # 
        """Initialize and start simulation - ALWAYS OS SYSTEM MODE"""
        self.event_log.log_event("SYSTEM", f"Starting {algorithm} simulation (Speed: {speed}x)")
        self.event_log.log_event("SYSTEM", f"Processes: {num_processes}, Quantum: {quantum}")
        
        if self.scheduler:
            self.reset_simulation()
        
        try:
            num_queues = 3 if algorithm == 'MLQ' else 1
            
            self.scheduler = CPUScheduler(
                algorithm=algorithm,
                quantum=quantum,
                num_queues=num_queues,
                event_callback=self.handle_scheduler_event
            )
            
            # ============================================================
            # ALWAYS use OS processes with RANDOM values
            # ============================================================
            self.processes = self.get_real_os_processes(num_processes)
            self.event_log.log_event("SYSTEM", f"Using OS processes with random values")
            
            # Add processes to scheduler
            for pcb in self.processes:
                self.scheduler.add_process(pcb)
                color = getattr(pcb, 'color', '#3498db')
                self.process_simulation.add_process(pcb.process_id, color)
                
                # Log process details
                self.event_log.log_event("INFO", 
                                       f"Process {pcb.process_id}: Arrival={pcb.arrival_time}s, "
                                       f"Burst={pcb.burst_time}s, Priority={pcb.priority}", 
                                       pcb.process_id)
            
            # Initialize dispatcher
            self.dispatcher = Dispatcher(self.scheduler)
            self.dispatcher.set_callbacks(
                state_callback=self.handle_state_update,
                visual_callback=self.handle_visual_update
            )
            self.dispatcher.set_simulation_speed(speed)
            
            # Start simulation in separate thread
            simulation_thread = threading.Thread(
                target=self.run_simulation,
                daemon=True
            )
            simulation_thread.start()
            
            self.event_log.log_event("SYSTEM", f"Simulation running ({speed}x speed)")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start simulation: {str(e)}")
            self.event_log.log_event("ERROR", f"Start failed: {str(e)}")
            self.control_panel.stop_simulation()
    
    def run_simulation(self):
        """Run simulation in background thread"""
        try:
            self.dispatcher.start_simulation(time_step=0.1)
            
            max_wait = 300
            start_time = time.time()
            
            while (self.dispatcher.is_running and 
                   (time.time() - start_time) < max_wait):
                time.sleep(0.1)
            
            if (time.time() - start_time) >= max_wait:
                self.event_queue.put(("ERROR", "Simulation timeout reached"))
            else:
                self.event_queue.put(("SIMULATION_COMPLETE", None))
            
        except Exception as e:
            self.event_queue.put(("ERROR", f"Simulation error: {str(e)}"))
    
    def handle_scheduler_event(self, event):
        """Handle events from scheduler"""
        event_type = event.get('type', '')
        process_id = event.get('process_id')
        details = event.get('details', '')
        
        if event_type == 'PROCESS_CREATED':
            self.event_log.log_event("INFO", f"Created: {details}", process_id)
        
        elif event_type == 'PROCESS_ARRIVED':
            self.event_log.log_event("INFO", f"Arrived at system", process_id)
            
            if self.scheduler:
                for pcb in self.scheduler.processes:
                    if pcb.process_id == process_id and pcb.state == PCB.STATE_READY:
                        self.process_simulation.update_process_state(process_id, PCB.STATE_READY)
            
        elif event_type == 'PROCESS_DISPATCHED':
            self.event_log.log_event("DISPATCH", details, process_id)
            
            self.process_simulation.move_to_cpu(process_id)
            self.process_simulation.update_process_state(process_id, PCB.STATE_RUNNING)
            
        elif event_type == 'PROCESS_COMPLETED':
            self.event_log.log_event("COMPLETE", details, process_id)
            
            self.process_simulation.update_process_state(process_id, PCB.STATE_TERMINATED)
            
        elif event_type == 'PROCESS_REINSERTED':
            self.event_log.log_event("WARNING", details, process_id)
            
            if self.scheduler:
                for pcb in self.scheduler.processes:
                    if pcb.process_id == process_id and pcb.state == PCB.STATE_READY:
                        color = getattr(pcb, 'color', '#3498db')
                        self.process_simulation.move_to_ram(process_id, color)
                        self.process_simulation.update_process_state(process_id, PCB.STATE_READY)
            
        elif event_type == 'QUEUES_INITIALIZED':
            self.event_log.log_event("SYSTEM", details)
        
        elif event_type == 'SIMULATION_RESET':
            self.event_log.log_event("SYSTEM", details)
    
    def handle_state_update(self, event_type, state_data):
        """Handle state updates from dispatcher"""
        self.event_queue.put(("STATE_UPDATE", (event_type, state_data)))
    
    def handle_visual_update(self, progress_data):
        """Handle visual updates from dispatcher"""
        self.event_queue.put(("VISUAL_UPDATE", progress_data))
    
    def update_gui(self):
        """Periodic GUI update from event queue"""
        try:
            while True:
                try:
                    event_type, data = self.event_queue.get_nowait()
                    
                    if event_type == "STATE_UPDATE":
                        self.process_state_update(*data)
                    elif event_type == "VISUAL_UPDATE":
                        self.process_visual_update(data)
                    elif event_type == "SIMULATION_COMPLETE":
                        self.process_simulation_complete()
                    elif event_type == "ERROR":
                        self.event_log.log_event("ERROR", data)
                    
                except queue.Empty:
                    break
            
            if self.scheduler:
                all_processes = []
                
                if hasattr(self.scheduler, 'processes'):
                    all_processes = self.scheduler.processes
                
                process_dicts = []
                for pcb in all_processes:
                    color = getattr(pcb, 'color', '#3498db')
                    
                    progress = 0
                    if pcb.state == PCB.STATE_RUNNING and pcb.burst_time > 0:
                        progress = ((pcb.burst_time - pcb.remaining_time) / pcb.burst_time) * 100
                    
                    # Calculate turnaround time if not already set
                    turnaround_time = 0
                    if hasattr(pcb, 'turnaround_time') and pcb.turnaround_time is not None:
                        turnaround_time = pcb.turnaround_time
                    elif pcb.state == PCB.STATE_TERMINATED and hasattr(pcb, 'finish_time') and pcb.finish_time is not None:
                        turnaround_time = pcb.finish_time - pcb.arrival_time
                    
                    # Create process dictionary with START TIME
                    process_dict = {
                        'ProcessID': pcb.process_id,
                        'PID': getattr(pcb, 'os_pid', 'N/A'),
                        'State': pcb.state,
                        'ArrivalTime': pcb.arrival_time,
                        'StartTime': pcb.start_time if hasattr(pcb, 'start_time') else None,  # ADDED
                        'BurstTime': pcb.burst_time,
                        'RemainingTime': pcb.remaining_time,
                        'Priority': pcb.priority,
                        'QueueLevel': getattr(pcb, 'queue_level', 0),
                        'WaitingTime': pcb.waiting_time,
                        'ResponseTime': pcb.response_time if hasattr(pcb, 'response_time') else None,
                        'CompletionTime': pcb.finish_time if hasattr(pcb, 'finish_time') else None,
                        'TurnaroundTime': turnaround_time,
                        'Color': color,
                        'Progress': progress
                    }
                    process_dicts.append(process_dict)
                
                # Update the process table with new data including StartTime
                self.process_table.update_table(process_dicts)
                
                # Update statistics
                stats = self.scheduler.get_statistics()
                self.control_panel.update_statistics(stats)
                
                # Update Gantt chart
                gantt_data = self.scheduler.get_gantt_data()
                self.gantt_chart.update_chart(gantt_data)
                
                # Update performance graphs
                self.performance_graphs.update_graphs()
                
                # Update CPU progress if a process is running
                if self.scheduler and self.scheduler.current_process:
                    current_pcb = self.scheduler.current_process
                    if current_pcb.burst_time > 0:
                        progress = ((current_pcb.burst_time - current_pcb.remaining_time) / 
                                    current_pcb.burst_time) * 100
                        self.process_simulation.update_cpu_progress(progress)
            
        except Exception as e:
            print(f"GUI update error: {e}")
        
        # Schedule next GUI update
        self.root.after(100, self.update_gui)
    
    def process_state_update(self, event_type, state_data):
        """Process state update from dispatcher"""
        process_data = state_data.get('process')
        if not process_data:
            return
        
        process_id = process_data.get('ProcessID')
        state = process_data.get('State')
        
        if event_type == 'DISPATCH':
            color = process_data.get('Color', '#3498db')
            self.process_simulation.move_to_cpu(process_id)
            self.process_simulation.update_process_state(process_id, PCB.STATE_RUNNING)
        
        elif event_type == 'SUSPEND':
            color = process_data.get('Color', '#3498db')
            self.process_simulation.move_to_ram(process_id, color)
            self.process_simulation.update_process_state(process_id, PCB.STATE_READY)
        
        elif event_type == 'TERMINATE':
            self.process_simulation.update_process_state(process_id, PCB.STATE_TERMINATED)
            self.root.after(2000, lambda pid=process_id: self.process_simulation.remove_process(pid))
    
    def process_visual_update(self, progress_data):
        """Process visual update"""
        if progress_data and self.scheduler and self.scheduler.current_process:
            process_id = progress_data.get('process_id')
            if process_id == self.scheduler.current_process.process_id:
                progress = progress_data.get('progress_percentage', 0)
                self.process_simulation.update_cpu_progress(progress)
    
    def process_simulation_complete(self):
        """Handle simulation completion"""
        self.event_log.log_event("SYSTEM", "Simulation completed successfully")
        self.control_panel.stop_simulation()
        
        if self.scheduler:
            stats = self.scheduler.get_statistics()
            completion_msg = f"Simulation completed!\n\n"
            completion_msg += f"Algorithm: {stats.get('Algorithm', 'N/A')}\n"
            completion_msg += f"Total Time: {stats.get('CurrentTime', 0):.2f}s\n"
            completion_msg += f"Throughput: {stats.get('Throughput', 0):.2f} processes/s\n"
            completion_msg += f"Avg Waiting Time: {stats.get('AverageWaitingTime', 0):.2f}s\n"
            completion_msg += f"Avg Turnaround Time: {stats.get('AverageTurnaroundTime', 0):.2f}s\n"
            completion_msg += f"CPU Utilization: {stats.get('CPUUtilization', 0):.1f}%"
            
            add_to_compare = messagebox.askyesno(
                "Simulation Complete", 
                completion_msg + "\n\nAdd these results to algorithm comparison?"
            )
            
            if add_to_compare:
                self.performance_graphs.add_current_to_comparison()
    
    def reset_simulation(self):
        """Reset simulation to initial state"""
        if self.dispatcher:
            self.dispatcher.stop_simulation()
        
        self.process_simulation.process_boxes.clear()
        self.process_simulation.process_labels.clear()
        self.process_simulation.current_process_in_cpu = None
        
        for widget in self.process_simulation.process_box_frame.winfo_children():
            widget.destroy()
        
        self.process_simulation.cpu_display.itemconfig(self.process_simulation.cpu_process_text, text="IDLE")
        self.process_simulation.cpu_display.coords(self.process_simulation.cpu_progress, 10, 100, 10, 120)
        
        self.event_log.clear_log()
        self.gantt_chart.clear_chart()
        
        self.performance_graphs.cpu_utilization_history.clear()
        self.performance_graphs.throughput_history.clear()
        self.performance_graphs._clear_cpu_chart()
        self.performance_graphs._clear_throughput_chart()
        
        for item in self.process_table.tree.get_children():
            self.process_table.tree.delete(item)
        
        self.control_panel.update_statistics({})
        
        self.scheduler = None
        self.dispatcher = None
        self.processes = []
        self.custom_processes = None
        
        self.event_log.log_event("SYSTEM", "Simulation reset")
    
    def on_closing(self):
        """Handle window closing"""
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            if self.dispatcher and self.dispatcher.is_running:
                self.dispatcher.stop_simulation()
            
            self.root.destroy()


def main():
    """Main entry point"""
    root = tk.Tk()
    app = CPUSchedulingGUI(root)
    
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    root.mainloop()


if __name__ == "__main__":
    main()