import tkinter as tk
from tkinter import ttk

class ProcessSimulationWidget:
    """Process Simulation Widget for visual process movement"""
    
    def __init__(self, parent):
        self.frame = ttk.LabelFrame(parent, text="Process Visualization", padding=10)
        
        # Don't auto-size - we'll set size manually
        self.frame.pack_propagate(False)
        
        # Create main container
        container = ttk.Frame(self.frame)
        container.pack(fill="both", expand=True)
        
        # RAM section (left)
        ram_frame = ttk.LabelFrame(container, text="RAM (Ready Queue)", padding=5)
        ram_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Create scrollable frame for RAM
        ram_canvas = tk.Canvas(ram_frame, highlightthickness=0)
        ram_scrollbar = ttk.Scrollbar(ram_frame, orient="vertical", command=ram_canvas.yview)
        self.process_box_frame = ttk.Frame(ram_canvas)
        
        self.process_box_frame.bind(
            "<Configure>",
            lambda e: ram_canvas.configure(scrollregion=ram_canvas.bbox("all"))
        )
        
        ram_canvas.create_window((0, 0), window=self.process_box_frame, anchor="nw")
        ram_canvas.configure(yscrollcommand=ram_scrollbar.set)
        
        ram_canvas.pack(side="left", fill="both", expand=True)
        ram_scrollbar.pack(side="right", fill="y")
        
        # CPU section (right)
        cpu_frame = ttk.LabelFrame(container, text="CPU", padding=5)
        cpu_frame.pack(side="right", fill="both")
        
        # Create CPU display
        self.cpu_display = tk.Canvas(cpu_frame, width=150, height=200, bg='white', highlightthickness=1, highlightbackground="black")
        self.cpu_display.pack(pady=10)
        
        # Draw CPU representation
        self.cpu_display.create_rectangle(40, 40, 110, 110, fill='#f1c40f', outline='black', width=2)
        self.cpu_display.create_text(75, 75, text="CPU", font=('Arial', 12, 'bold'))
        
        # Process display area in CPU
        self.cpu_display.create_rectangle(20, 130, 130, 180, fill='#ecf0f1', outline='black')
        self.cpu_process_text = self.cpu_display.create_text(75, 155, text="IDLE", font=('Arial', 10))
        
        # Progress bar for CPU execution
        self.cpu_progress = self.cpu_display.create_rectangle(20, 130, 20, 180, fill='#2ecc71', width=0)
        
        # Store process visualization data
        self.process_boxes = {}  # process_id -> (canvas, rect, text)
        self.process_labels = {}  # process_id -> label
        self.current_process_in_cpu = None
    
    def add_process(self, process_id, color):
        """Add a process to RAM visualization"""
        # Create a frame for each process
        process_frame = ttk.Frame(self.process_box_frame)
        process_frame.pack(pady=2, fill="x")
        
        # Create process box
        canvas = tk.Canvas(process_frame, width=40, height=40, bg='white', highlightthickness=0)
        canvas.pack(side="left", padx=(0, 5))
        
        # Draw process box
        rect = canvas.create_rectangle(5, 5, 35, 35, fill=color, outline='black', width=1)
        text = canvas.create_text(20, 20, text=process_id, font=('Arial', 8, 'bold'), fill='white')
        
        # Create label with process info
        label = ttk.Label(process_frame, text=process_id, font=('Arial', 9))
        label.pack(side="left", fill="x", expand=True)
        
        # Store references
        self.process_boxes[process_id] = (canvas, rect, text)
        self.process_labels[process_id] = label
    
    def move_to_cpu(self, process_id):
        """Move process to CPU visualization"""
        if process_id in self.process_boxes:
            canvas, rect, text = self.process_boxes[process_id]
            
            # Update CPU display
            self.cpu_display.itemconfig(self.cpu_process_text, text=process_id)
            self.current_process_in_cpu = process_id
            
            # Hide the process from RAM
            canvas.pack_forget()
            if process_id in self.process_labels:
                self.process_labels[process_id].pack_forget()
    
    def move_to_ram(self, process_id, color):
        """Move process back to RAM visualization"""
        if process_id in self.process_boxes:
            canvas, rect, text = self.process_boxes[process_id]
            
            # Show the process in RAM
            canvas.pack(side="left", padx=(0, 5))
            if process_id in self.process_labels:
                self.process_labels[process_id].pack(side="left", fill="x", expand=True)
            
            # Update CPU display
            if self.current_process_in_cpu == process_id:
                self.cpu_display.itemconfig(self.cpu_process_text, text="IDLE")
                self.current_process_in_cpu = None
    
    def remove_process(self, process_id):
        """Remove process from visualization"""
        if process_id in self.process_boxes:
            canvas, rect, text = self.process_boxes[process_id]
            canvas.destroy()
            del self.process_boxes[process_id]
        
        if process_id in self.process_labels:
            self.process_labels[process_id].destroy()
            del self.process_labels[process_id]
    
    def update_process_state(self, process_id, state):
        """Update process state in visualization"""
        if process_id in self.process_labels:
            label = self.process_labels[process_id]
            current_text = label.cget("text")
            # Remove any existing state indicator
            base_text = process_id
            if ' [' in current_text:
                base_text = current_text.split(' [')[0]
            
            state_symbols = {
                'RUNNING': '▶',
                'READY': '⏸',
                'WAITING': '⏳',
                'TERMINATED': '✓',
                'NEW': '🆕'
            }
            
            symbol = state_symbols.get(state, '')
            new_text = f"{base_text} [{symbol}]"
            label.config(text=new_text)
    
    def update_cpu_progress(self, percentage):
        """Update CPU progress bar"""
        width = max(1, int(percentage * 1.1))  # Scale to fit the width
        self.cpu_display.coords(self.cpu_progress, 20, 130, 20 + width, 180)