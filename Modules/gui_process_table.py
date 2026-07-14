import tkinter as tk
from tkinter import ttk

class ProcessTableWidget:
    """Process Table Widget for displaying process details"""
    
    def __init__(self, parent):
        self.frame = ttk.LabelFrame(parent, text="Process Table", padding=10)
        
        # Don't auto-size - size will be set by main.py
        self.frame.pack_propagate(False)
        
        # Create treeview with scrollbars
        tree_frame = ttk.Frame(self.frame)
        tree_frame.pack(fill="both", expand=True, pady=(5, 0))
        
        # Create scrollbars
        vsb = ttk.Scrollbar(tree_frame, orient="vertical")
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal")
        
        # Create treeview with START TIME column
        self.tree = ttk.Treeview(tree_frame, 
                                 columns=("PID", "State", "Arrival", "Start", "Burst", "Remaining", 
                                          "Priority", "Queue", "Waiting", "Response", "Completion", "Turnaround"),
                                 yscrollcommand=vsb.set,
                                 xscrollcommand=hsb.set,
                                 height=10)
        
        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)
        
        # Define columns
        self.tree.heading("#0", text="Process ID")
        self.tree.column("#0", width=80)
        
        columns = ["PID", "State", "Arrival", "Start", "Burst", "Remaining", 
                   "Priority", "Queue", "Waiting", "Response", "Completion", "Turnaround"]
        
        # Configure column widths
        column_widths = {
            "PID": 60,
            "State": 100,
            "Arrival": 70,
            "Start": 70,  # New column for Start Time
            "Burst": 70,
            "Remaining": 80,
            "Priority": 60,
            "Queue": 60,
            "Waiting": 70,
            "Response": 70,
            "Completion": 80,
            "Turnaround": 80
        }
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=column_widths.get(col, 70))
        
        # Pack treeview and scrollbars
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        # Configure grid weights
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        # Statistics frame at bottom
        stats_frame = ttk.Frame(self.frame)
        stats_frame.pack(fill="x", pady=(10, 0))
        
        # Statistics labels
        self.stats_labels = {}
        stats = [
            ("Total:", "total_processes"),
            ("Running:", "running"),
            ("Ready:", "ready"),
            ("Completed:", "completed"),
            ("Avg Wait:", "avg_wait"),
            ("Avg Turnaround:", "avg_turnaround")
        ]
        
        for i, (label_text, key) in enumerate(stats):
            label = ttk.Label(stats_frame, text=label_text, font=('Arial', 9))
            label.grid(row=0, column=i*2, padx=(5, 2), sticky="w")
            
            value_label = ttk.Label(stats_frame, text="0", font=('Arial', 9, 'bold'))
            value_label.grid(row=0, column=i*2+1, padx=(2, 5), sticky="w")
            self.stats_labels[key] = value_label
    
    def update_table(self, processes):
        """Update table with process data"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Add processes
        running_count = ready_count = completed_count = 0
        total_wait = total_turnaround = 0
        
        for pcb_dict in processes:
            # Get values with defaults
            pid = pcb_dict.get('PID', '')
            state = pcb_dict.get('State', '')
            arrival = f"{pcb_dict.get('ArrivalTime', 0):.1f}"
            
            # NEW: Start Time column
            start_time = pcb_dict.get('StartTime', None)
            start = f"{start_time:.1f}" if start_time is not None else "N/A"
            
            burst = f"{pcb_dict.get('BurstTime', 0):.1f}"
            remaining = f"{pcb_dict.get('RemainingTime', 0):.1f}"
            priority = pcb_dict.get('Priority', 0)
            queue_level = pcb_dict.get('QueueLevel', 0)
            
            # Format times
            waiting = f"{pcb_dict.get('WaitingTime', 0):.1f}"
            response = f"{pcb_dict.get('ResponseTime', 0):.1f}" if pcb_dict.get('ResponseTime') is not None else "N/A"
            completion = f"{pcb_dict.get('CompletionTime', 0):.1f}" if pcb_dict.get('CompletionTime') is not None else "N/A"
            
            # Get turnaround time
            turnaround_val = pcb_dict.get('TurnaroundTime', 0)
            if turnaround_val is not None and turnaround_val > 0:
                turnaround = f"{turnaround_val:.1f}"
            else:
                turnaround = "N/A"
            
            # Insert into tree
            item_id = self.tree.insert("", "end", 
                                      text=pcb_dict.get('ProcessID', ''),
                                      values=(pid, state, arrival, start, burst, remaining, 
                                              priority, queue_level, waiting, response, completion, turnaround))
            
            # Color code based on state
            color_map = {
                'RUNNING': '#2ecc71',  # Green
                'READY': '#f39c12',    # Orange
                'WAITING': '#e74c3c',   # Red
                'TERMINATED': '#95a5a6', # Gray
                'NEW': '#3498db'        # Blue
            }
            
            if state in color_map:
                self.tree.tag_configure(state, background=color_map[state])
                self.tree.item(item_id, tags=(state,))
            
            # Count states
            if state == 'RUNNING':
                running_count += 1
            elif state == 'READY':
                ready_count += 1
            elif state == 'TERMINATED':
                completed_count += 1
                
                # Add to averages
                wait_time = pcb_dict.get('WaitingTime', 0)
                turnaround_time = pcb_dict.get('TurnaroundTime', 0)
                
                if wait_time is not None:
                    total_wait += wait_time
                if turnaround_time is not None:
                    total_turnaround += turnaround_time

        # Update statistics labels
        if self.stats_labels:
            self.stats_labels['total_processes'].config(text=str(len(processes)))
            self.stats_labels['running'].config(text=str(running_count))
            self.stats_labels['ready'].config(text=str(ready_count))
            self.stats_labels['completed'].config(text=str(completed_count))
            
            avg_wait = total_wait / completed_count if completed_count > 0 else 0
            avg_turn = total_turnaround / completed_count if completed_count > 0 else 0
            
            self.stats_labels['avg_wait'].config(text=f"{avg_wait:.2f}")
            self.stats_labels['avg_turnaround'].config(text=f"{avg_turn:.2f}")