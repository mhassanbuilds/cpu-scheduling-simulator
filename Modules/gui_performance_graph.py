import tkinter as tk
from tkinter import ttk, messagebox
import time
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class PerformanceGraphsWidget:
    
    def __init__(self, parent, gui):
        self.frame = ttk.LabelFrame(parent, text="Performance Graphs", padding=10)
        self.gui = gui
        
        # Don't auto-size - size will be set by main.py
        self.frame.pack_propagate(False)
        
        # Create notebook for multiple graphs
        self.notebook = ttk.Notebook(self.frame)
        self.notebook.pack(fill="both", expand=True)
        
        # Tab 1: CPU Utilization
        self.cpu_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.cpu_frame, text="CPU Utilization")
        
        # Tab 2: Throughput
        self.throughput_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.throughput_frame, text="Throughput")
        
        # Tab 3: Algorithm Comparison
        self.comparison_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.comparison_frame, text="Algorithm Comparison")
        
        # Store historical data
        self.cpu_utilization_history = []
        self.throughput_history = []
        self.comparison_data = {}  # algorithm -> {avg_wait, avg_turnaround, throughput}
        
        # Timer for updating graphs
        self.last_update_time = time.time()
        self.update_interval = 2.0  # Update graphs every 2 seconds
        
        # Setup all tabs
        self._setup_cpu_tab()
        self._setup_throughput_tab()
        self._setup_comparison_tab()
        
        # Bind mouse wheel after all canvases are created
        self._bind_mousewheel()
    
    def _setup_cpu_tab(self):
        """Setup CPU utilization tab with scrollbars"""
        # Create main container frame
        main_container = ttk.Frame(self.cpu_frame)
        main_container.pack(fill="both", expand=True)
        
        # Create scrollbars
        v_scrollbar = ttk.Scrollbar(main_container, orient="vertical")
        h_scrollbar = ttk.Scrollbar(main_container, orient="horizontal")
        
        # Create canvas for the figure with scrollbars
        self.cpu_canvas_frame = tk.Canvas(main_container, 
                                         yscrollcommand=v_scrollbar.set,
                                         xscrollcommand=h_scrollbar.set,
                                         bg='#f0f0f0')
        
        v_scrollbar.config(command=self.cpu_canvas_frame.yview)
        h_scrollbar.config(command=self.cpu_canvas_frame.xview)
        
        # Pack scrollbars and canvas
        v_scrollbar.pack(side="right", fill="y")
        h_scrollbar.pack(side="bottom", fill="x")
        self.cpu_canvas_frame.pack(side="left", fill="both", expand=True)
        
        # Create matplotlib figure - MUCH SMALLER SIZE (6x3)
        self.cpu_figure = Figure(figsize=(6, 3), dpi=80, facecolor='#f0f0f0')
        self.cpu_ax = self.cpu_figure.add_subplot(111)
        self.cpu_ax.set_facecolor('#ffffff')
        
        # Create FigureCanvasTkAgg on the canvas
        self.cpu_fig_canvas = FigureCanvasTkAgg(self.cpu_figure, master=self.cpu_canvas_frame)
        self.cpu_fig_canvas.draw()
        
        # Get the Figure's Tk widget
        self.cpu_fig_widget = self.cpu_fig_canvas.get_tk_widget()
        
        # Add the figure widget to the canvas
        self.cpu_canvas_frame.create_window((0, 0), window=self.cpu_fig_widget, anchor="nw")
        
        # Configure scroll region
        self.cpu_fig_widget.update_idletasks()
        self.cpu_canvas_frame.config(scrollregion=self.cpu_canvas_frame.bbox("all"))
        
        # Bind to configure event to update scroll region when widget changes
        self.cpu_fig_widget.bind("<Configure>", lambda e: self.cpu_canvas_frame.config(scrollregion=self.cpu_canvas_frame.bbox("all")))
        
        # Initialize empty chart
        self._clear_cpu_chart()
    
    def _setup_throughput_tab(self):
        """Setup throughput tab with scrollbars"""
        # Create main container frame
        main_container = ttk.Frame(self.throughput_frame)
        main_container.pack(fill="both", expand=True)
        
        # Create scrollbars
        v_scrollbar = ttk.Scrollbar(main_container, orient="vertical")
        h_scrollbar = ttk.Scrollbar(main_container, orient="horizontal")
        
        # Create canvas for the figure with scrollbars
        self.throughput_canvas_frame = tk.Canvas(main_container, 
                                                yscrollcommand=v_scrollbar.set,
                                                xscrollcommand=h_scrollbar.set,
                                                bg='#f0f0f0')
        
        v_scrollbar.config(command=self.throughput_canvas_frame.yview)
        h_scrollbar.config(command=self.throughput_canvas_frame.xview)
        
        # Pack scrollbars and canvas
        v_scrollbar.pack(side="right", fill="y")
        h_scrollbar.pack(side="bottom", fill="x")
        self.throughput_canvas_frame.pack(side="left", fill="both", expand=True)
        
        # Create matplotlib figure - MUCH SMALLER SIZE (6x3)
        self.throughput_figure = Figure(figsize=(6, 3), dpi=80, facecolor='#f0f0f0')
        self.throughput_ax = self.throughput_figure.add_subplot(111)
        self.throughput_ax.set_facecolor('#ffffff')
        
        # Create FigureCanvasTkAgg on the canvas
        self.throughput_fig_canvas = FigureCanvasTkAgg(self.throughput_figure, master=self.throughput_canvas_frame)
        self.throughput_fig_canvas.draw()
        
        # Get the Figure's Tk widget
        self.throughput_fig_widget = self.throughput_fig_canvas.get_tk_widget()
        
        # Add the figure widget to the canvas
        self.throughput_canvas_frame.create_window((0, 0), window=self.throughput_fig_widget, anchor="nw")
        
        # Configure scroll region
        self.throughput_fig_widget.update_idletasks()
        self.throughput_canvas_frame.config(scrollregion=self.throughput_canvas_frame.bbox("all"))
        
        # Bind to configure event to update scroll region when widget changes
        self.throughput_fig_widget.bind("<Configure>", lambda e: self.throughput_canvas_frame.config(scrollregion=self.throughput_canvas_frame.bbox("all")))
        
        # Initialize empty chart
        self._clear_throughput_chart()
    
    def _setup_comparison_tab(self):
        """Setup algorithm comparison tab with scrollbars"""
        # Create main container frame
        main_container = ttk.Frame(self.comparison_frame)
        main_container.pack(fill="both", expand=True)
        
        # Controls frame (fixed, no scroll)
        controls_frame = ttk.Frame(main_container)
        controls_frame.pack(fill="x", padx=5, pady=(0, 5))
        
        # Add comparison button
        ttk.Button(
            controls_frame,
            text="Add Current to Comparison",
            command=self.add_current_to_comparison,
            width=20
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            controls_frame,
            text="Clear Comparison",
            command=self.clear_comparison,
            width=15
        ).pack(side="left")
        
        # Create scrollbars container
        scroll_container = ttk.Frame(main_container)
        scroll_container.pack(fill="both", expand=True)
        
        # Create scrollbars
        v_scrollbar = ttk.Scrollbar(scroll_container, orient="vertical")
        h_scrollbar = ttk.Scrollbar(scroll_container, orient="horizontal")
        
        # Create canvas for the figure with scrollbars
        self.comparison_canvas_frame = tk.Canvas(scroll_container, 
                                                yscrollcommand=v_scrollbar.set,
                                                xscrollcommand=h_scrollbar.set,
                                                bg='#f0f0f0')
        
        v_scrollbar.config(command=self.comparison_canvas_frame.yview)
        h_scrollbar.config(command=self.comparison_canvas_frame.xview)
        
        # Pack scrollbars and canvas
        v_scrollbar.pack(side="right", fill="y")
        h_scrollbar.pack(side="bottom", fill="x")
        self.comparison_canvas_frame.pack(side="left", fill="both", expand=True)
        
        # Create matplotlib figure - MUCH SMALLER SIZE (6x3)
        self.comparison_figure = Figure(figsize=(6, 3), dpi=80, facecolor='#f0f0f0')
        self.comparison_ax = self.comparison_figure.add_subplot(111)
        self.comparison_ax.set_facecolor('#ffffff')
        
        # Create FigureCanvasTkAgg on the canvas
        self.comparison_fig_canvas = FigureCanvasTkAgg(self.comparison_figure, master=self.comparison_canvas_frame)
        self.comparison_fig_canvas.draw()
        
        # Get the Figure's Tk widget
        self.comparison_fig_widget = self.comparison_fig_canvas.get_tk_widget()
        
        # Add the figure widget to the canvas
        self.comparison_canvas_frame.create_window((0, 0), window=self.comparison_fig_widget, anchor="nw")
        
        # Configure scroll region
        self.comparison_fig_widget.update_idletasks()
        self.comparison_canvas_frame.config(scrollregion=self.comparison_canvas_frame.bbox("all"))
        
        # Bind to configure event to update scroll region when widget changes
        self.comparison_fig_widget.bind("<Configure>", lambda e: self.comparison_canvas_frame.config(scrollregion=self.comparison_canvas_frame.bbox("all")))
        
        # Initialize empty chart
        self._clear_comparison_chart()
    
    def _bind_mousewheel(self):
        """Bind mouse wheel events for scrolling"""
        # Bind to all canvas frames
        for canvas in [self.cpu_canvas_frame, self.throughput_canvas_frame, self.comparison_canvas_frame]:
            canvas.bind("<MouseWheel>", self._on_mousewheel)
            canvas.bind("<Shift-MouseWheel>", self._on_shift_mousewheel)
    
    def _on_mousewheel(self, event):
        """Handle mouse wheel scrolling (vertical)"""
        # Get the canvas that received the event
        widget = event.widget
        
        if widget == self.cpu_canvas_frame:
            self.cpu_canvas_frame.yview_scroll(int(-1*(event.delta/120)), "units")
        elif widget == self.throughput_canvas_frame:
            self.throughput_canvas_frame.yview_scroll(int(-1*(event.delta/120)), "units")
        elif widget == self.comparison_canvas_frame:
            self.comparison_canvas_frame.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def _on_shift_mousewheel(self, event):
        """Handle shift+mouse wheel scrolling (horizontal)"""
        # Get the canvas that received the event
        widget = event.widget
        
        if widget == self.cpu_canvas_frame:
            self.cpu_canvas_frame.xview_scroll(int(-1*(event.delta/120)), "units")
        elif widget == self.throughput_canvas_frame:
            self.throughput_canvas_frame.xview_scroll(int(-1*(event.delta/120)), "units")
        elif widget == self.comparison_canvas_frame:
            self.comparison_canvas_frame.xview_scroll(int(-1*(event.delta/120)), "units")
    
    def _clear_cpu_chart(self):
        """Clear CPU utilization chart - FIXED LAYOUT"""
        self.cpu_ax.clear()
        self.cpu_ax.set_facecolor('#ffffff')
        self.cpu_ax.set_title("CPU Utilization Over Time", fontsize=10, fontweight='bold', pad=10)
        self.cpu_ax.set_xlabel("Time (seconds)", fontsize=8)
        self.cpu_ax.set_ylabel("CPU Utilization (%)", fontsize=8)
        self.cpu_ax.set_ylim(0, 100)
        self.cpu_ax.grid(True, alpha=0.2, linestyle='-')
        self.cpu_ax.text(0.5, 0.5, "No CPU utilization data yet", 
                        ha='center', va='center', transform=self.cpu_ax.transAxes,
                        fontsize=9, color='#666', style='italic')
        
        # MANUAL ADJUSTMENT - NO tight_layout
        self.cpu_figure.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.15)
        self.cpu_fig_canvas.draw()
        
        # Update scroll region after drawing
        self.cpu_fig_widget.update_idletasks()
        self.cpu_canvas_frame.config(scrollregion=self.cpu_canvas_frame.bbox("all"))
    
    def _clear_throughput_chart(self):
        """Clear throughput chart - FIXED LAYOUT"""
        self.throughput_ax.clear()
        self.throughput_ax.set_facecolor('#ffffff')
        self.throughput_ax.set_title("Throughput Over Time", fontsize=10, fontweight='bold', pad=10)
        self.throughput_ax.set_xlabel("Time (seconds)", fontsize=8)
        self.throughput_ax.set_ylabel("Throughput (processes/second)", fontsize=8)
        self.throughput_ax.grid(True, alpha=0.2, linestyle='-')
        self.throughput_ax.text(0.5, 0.5, "No throughput data yet", 
                               ha='center', va='center', transform=self.throughput_ax.transAxes,
                               fontsize=9, color='#666', style='italic')
        
        # MANUAL ADJUSTMENT - NO tight_layout
        self.throughput_figure.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.15)
        self.throughput_fig_canvas.draw()
        
        # Update scroll region after drawing
        self.throughput_fig_widget.update_idletasks()
        self.throughput_canvas_frame.config(scrollregion=self.throughput_canvas_frame.bbox("all"))
    
    def _clear_comparison_chart(self):
        """Clear comparison chart - FIXED LAYOUT"""
        self.comparison_ax.clear()
        self.comparison_ax.set_facecolor('#ffffff')
        self.comparison_ax.set_title("Algorithm Performance Comparison", fontsize=10, fontweight='bold', pad=10)
        self.comparison_ax.set_xlabel("Algorithms", fontsize=8)
        self.comparison_ax.grid(True, alpha=0.2, linestyle='-', axis='y')
        self.comparison_ax.text(0.5, 0.5, "No comparison data yet\n\nClick 'Add Current to Comparison'", 
                               ha='center', va='center', transform=self.comparison_ax.transAxes,
                               fontsize=9, color='#666', style='italic')
        
        # MANUAL ADJUSTMENT - NO tight_layout
        self.comparison_figure.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.15)
        self.comparison_fig_canvas.draw()
        
        # Update scroll region after drawing
        self.comparison_fig_widget.update_idletasks()
        self.comparison_canvas_frame.config(scrollregion=self.comparison_canvas_frame.bbox("all"))
    
    def update_graphs(self, force=False):
        """Update performance graphs if needed"""
        current_time = time.time()
        
        if force or (current_time - self.last_update_time) >= self.update_interval:
            self.last_update_time = current_time
            
            # Update CPU utilization graph
            if self.gui.scheduler:
                self._update_cpu_utilization()
                self._update_throughput()
    
    def _update_cpu_utilization(self):
        """Update CPU utilization graph - FIXED LAYOUT"""
        if not self.gui.scheduler:
            return
        
        try:
            # Calculate current CPU utilization
            total_time = self.gui.scheduler.current_time
            busy_time = 0
            
            if hasattr(self.gui.scheduler, 'gantt_data'):
                for entry in self.gui.scheduler.gantt_data:
                    busy_time += (entry['end'] - entry['start'])
            
            utilization = (busy_time / total_time * 100) if total_time > 0 else 0
            
            # Add to history
            self.cpu_utilization_history.append((total_time, utilization))
            
            # Keep only last 25 points for cleaner display
            if len(self.cpu_utilization_history) > 25:
                self.cpu_utilization_history.pop(0)
            
            # Update chart
            self.cpu_ax.clear()
            
            if self.cpu_utilization_history:
                times, utils = zip(*self.cpu_utilization_history)
                
                # Plot line with thinner line and smaller markers
                self.cpu_ax.plot(times, utils, 'b-', linewidth=1.5, marker='o', 
                                markersize=3, markerfacecolor='white', markeredgewidth=1, 
                                markeredgecolor='blue', label='CPU Utilization')
                
                # Fill area under curve - LIGHTER COLOR
                self.cpu_ax.fill_between(times, 0, utils, alpha=0.15, color='#3498db')
                
                # Add current value annotation - BETTER POSITION
                if len(utils) > 0:
                    last_util = utils[-1]
                    last_time = times[-1]
                    
                    # Add value as text at the end
                    self.cpu_ax.text(last_time, last_util + 1.5, f'{last_util:.1f}%', 
                                    fontsize=8, fontweight='bold', color='blue',
                                    ha='center', va='bottom')
            
            # Set titles and labels with PROPER FONT SIZES
            self.cpu_ax.set_title(f"CPU Utilization (Current: {utilization:.1f}%)", 
                                 fontsize=10, fontweight='bold', pad=10)
            self.cpu_ax.set_xlabel("Time (seconds)", fontsize=8)
            self.cpu_ax.set_ylabel("CPU Utilization (%)", fontsize=8)
            self.cpu_ax.set_ylim(0, 100)
            self.cpu_ax.grid(True, alpha=0.2, linestyle='-')
            
            # Add legend with better positioning
            if self.cpu_utilization_history:
                self.cpu_ax.legend(loc='upper right', fontsize=7)
            
            # Add horizontal line at 50% for reference
            self.cpu_ax.axhline(y=50, color='gray', linestyle=':', alpha=0.5, linewidth=0.8)
            
            # Auto-scale x-axis to show all data
            if self.cpu_utilization_history:
                min_time = min(times)
                max_time = max(times)
                padding = (max_time - min_time) * 0.05  # 5% padding
                self.cpu_ax.set_xlim(min_time - padding, max_time + padding)
            
            # MANUAL ADJUSTMENT - NO tight_layout, use fixed margins
            self.cpu_figure.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.15)
            self.cpu_fig_canvas.draw()
            
            # Update scroll region after drawing
            self.cpu_fig_widget.update_idletasks()
            self.cpu_canvas_frame.config(scrollregion=self.cpu_canvas_frame.bbox("all"))
            
        except Exception as e:
            print(f"Error updating CPU utilization graph: {e}")
    
    def _update_throughput(self):
        """Update throughput graph - FIXED LAYOUT"""
        if not self.gui.scheduler:
            return
        
        try:
            total_time = self.gui.scheduler.current_time
            
            # Count completed processes
            completed = 0
            if hasattr(self.gui.scheduler, 'processes'):
                for pcb in self.gui.scheduler.processes:
                    if pcb.state == "TERMINATED":
                        completed += 1
            
            # Calculate throughput (processes per second)
            throughput = completed / total_time if total_time > 0 else 0
            
            # Add to history
            self.throughput_history.append((total_time, throughput))
            
            # Keep only last 25 points for cleaner display
            if len(self.throughput_history) > 25:
                self.throughput_history.pop(0)
            
            # Update chart
            self.throughput_ax.clear()
            
            if self.throughput_history:
                times, throughputs = zip(*self.throughput_history)
                
                # Plot line with thinner line and smaller markers
                self.throughput_ax.plot(times, throughputs, 'g-', linewidth=1.5, marker='s', 
                                       markersize=3, markerfacecolor='white', markeredgewidth=1, 
                                       markeredgecolor='green', label='Throughput')
                
                # Add current value annotation
                if len(throughputs) > 0:
                    last_throughput = throughputs[-1]
                    last_time = times[-1]
                    
                    # Add value as text at the end
                    self.throughput_ax.text(last_time, last_throughput + 0.02, 
                                           f'{last_throughput:.2f}/s', 
                                           fontsize=8, fontweight='bold', color='green',
                                           ha='center', va='bottom')
            
            # Set titles and labels with PROPER FONT SIZES
            self.throughput_ax.set_title(f"Throughput (Current: {throughput:.2f}/s)", 
                                        fontsize=10, fontweight='bold', pad=10)
            self.throughput_ax.set_xlabel("Time (seconds)", fontsize=8)
            self.throughput_ax.set_ylabel("Throughput (processes/second)", fontsize=8)
            self.throughput_ax.grid(True, alpha=0.2, linestyle='-')
            
            # Add legend with better positioning
            if self.throughput_history:
                self.throughput_ax.legend(loc='upper right', fontsize=7)
            
            # Auto-scale to show all data nicely
            if self.throughput_history:
                min_time = min(times)
                max_time = max(times)
                min_throughput = min(throughputs)
                max_throughput = max(throughputs)
                
                padding_x = (max_time - min_time) * 0.05  # 5% padding
                padding_y = max_throughput * 0.1  # 10% headroom
                
                self.throughput_ax.set_xlim(min_time - padding_x, max_time + padding_x)
                self.throughput_ax.set_ylim(0, max_throughput + padding_y)
            
            # MANUAL ADJUSTMENT - NO tight_layout, use fixed margins
            self.throughput_figure.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.15)
            self.throughput_fig_canvas.draw()
            
            # Update scroll region after drawing
            self.throughput_fig_widget.update_idletasks()
            self.throughput_canvas_frame.config(scrollregion=self.throughput_canvas_frame.bbox("all"))
            
        except Exception as e:
            print(f"Error updating throughput graph: {e}")
    
    def add_current_to_comparison(self):
        """Add current simulation results to comparison"""
        if not self.gui.scheduler:
            messagebox.showwarning("No Data", "No simulation data to add to comparison.")
            return
        
        try:
            # Get algorithm name
            algorithm = self.gui.scheduler.algorithm
            
            # Get statistics
            stats = self.gui.scheduler.get_statistics()
            
            # Extract key metrics
            avg_wait = stats.get('AverageWaitingTime', 0)
            avg_turnaround = stats.get('AverageTurnaroundTime', 0)
            throughput = stats.get('Throughput', 0)
            cpu_utilization = stats.get('CPUUtilization', 0)
            
            # Add to comparison data
            self.comparison_data[algorithm] = {
                'avg_wait': avg_wait,
                'avg_turnaround': avg_turnaround,
                'throughput': throughput,
                'cpu_utilization': cpu_utilization
            }
            
            # Update comparison chart
            self._update_comparison_chart()
            
            self.gui.event_log.log_event("INFO", f"Added {algorithm} results to comparison")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to add to comparison: {str(e)}")
    
    def _update_comparison_chart(self):
        """Update algorithm comparison chart - FIXED LAYOUT"""
        if not self.comparison_data:
            self._clear_comparison_chart()
            return
        
        try:
            self.comparison_ax.clear()
            
            algorithms = list(self.comparison_data.keys())
            
            # Prepare data for grouped bar chart
            avg_waits = [self.comparison_data[alg]['avg_wait'] for alg in algorithms]
            avg_turnarounds = [self.comparison_data[alg]['avg_turnaround'] for alg in algorithms]
            throughputs = [self.comparison_data[alg]['throughput'] for alg in algorithms]
            cpu_utils = [self.comparison_data[alg]['cpu_utilization'] for alg in algorithms]
            
            # Create grouped bar chart
            x = np.arange(len(algorithms))
            width = 0.15  # Narrower bars for smaller chart
            
            # Plot bars with better colors and spacing
            bars1 = self.comparison_ax.bar(x - width*1.5, avg_waits, width, 
                                          label='Wait Time', color='#e74c3c', alpha=0.9, edgecolor='black', linewidth=0.5)
            bars2 = self.comparison_ax.bar(x - width/2, avg_turnarounds, width, 
                                          label='Turnaround Time', color='#3498db', alpha=0.9, edgecolor='black', linewidth=0.5)
            bars3 = self.comparison_ax.bar(x + width/2, throughputs, width, 
                                          label='Throughput', color='#2ecc71', alpha=0.9, edgecolor='black', linewidth=0.5)
            bars4 = self.comparison_ax.bar(x + width*1.5, cpu_utils, width,
                                          label='CPU Util', color='#f39c12', alpha=0.9, edgecolor='black', linewidth=0.5)
            
            # Add value labels on bars (only if there's space)
            def add_bar_labels(bars, decimal_places=1):
                for bar in bars:
                    height = bar.get_height()
                    if height > 0 and height < 1000:  # Only show label for reasonable values
                        self.comparison_ax.annotate(f'{height:.{decimal_places}f}',
                                                   xy=(bar.get_x() + bar.get_width() / 2, height),
                                                   xytext=(0, 1),  # 1 point vertical offset
                                                   textcoords="offset points",
                                                   ha='center', va='bottom', fontsize=6, fontweight='bold')
            
            add_bar_labels(bars1)  # Avg wait time
            add_bar_labels(bars2)  # Avg turnaround time
            add_bar_labels(bars3, 2)  # Throughput (2 decimal places)
            add_bar_labels(bars4, 1)  # CPU utilization
            
            # Configure axes with SMALLER FONT SIZES
            self.comparison_ax.set_xlabel('Algorithms', fontsize=8)
            self.comparison_ax.set_ylabel('Metrics', fontsize=8)
            self.comparison_ax.set_title('Algorithm Performance Comparison', fontsize=10, fontweight='bold', pad=10)
            self.comparison_ax.set_xticks(x)
            self.comparison_ax.set_xticklabels(algorithms, rotation=0, ha='center', fontsize=7, fontweight='bold')
            
            # Set y-axis limit
            all_values = avg_waits + avg_turnarounds + throughputs + cpu_utils
            max_value = max(all_values) if all_values else 10
            self.comparison_ax.set_ylim(0, max_value * 1.15)  # 15% headroom
            
            # Add grid - MORE VISIBLE
            self.comparison_ax.grid(True, alpha=0.2, linestyle='-', axis='y')
            
            # Add legend - BETTER POSITION (inside plot if space allows)
            if len(algorithms) <= 3:
                self.comparison_ax.legend(loc='upper right', fontsize=6)
            else:
                self.comparison_ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=6)
                # Adjust for external legend
                self.comparison_figure.subplots_adjust(left=0.12, right=0.75, top=0.92, bottom=0.15)
            
            # MANUAL ADJUSTMENT - NO tight_layout
            self.comparison_figure.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.15)
            self.comparison_fig_canvas.draw()
            
            # Update scroll region after drawing
            self.comparison_fig_widget.update_idletasks()
            self.comparison_canvas_frame.config(scrollregion=self.comparison_canvas_frame.bbox("all"))
            
        except Exception as e:
            print(f"Error updating comparison chart: {e}")
    
    def clear_comparison(self):
        """Clear comparison data"""
        self.comparison_data.clear()
        self._clear_comparison_chart()
        self.gui.event_log.log_event("INFO", "Comparison data cleared")