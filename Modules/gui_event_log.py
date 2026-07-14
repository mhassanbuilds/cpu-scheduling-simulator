import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
from datetime import datetime

class EventLogWidget:    
    def __init__(self, parent):
        self.frame = ttk.LabelFrame(parent, text="Event Log", padding=10)
        
        # Don't auto-size - size will be set by main.py
        self.frame.grid_rowconfigure(0, weight=1) # Log area expands
        self.frame.grid_rowconfigure(1, weight=0) # Button frame is fixed size
        self.frame.grid_columnconfigure(0, weight=1)
        
        # 1. Create text widget with scrollbar (TAKES ROW 0 AND EXPANDS)
        self.text_widget = scrolledtext.ScrolledText(
            self.frame,
            font=('Consolas', 8),
            bg='#f9f9f9',
            relief='flat'
        )
        self.text_widget.grid(row=0, column=0, sticky="nsew", padx=0, pady=(0, 5))
        
        # 2. Button frame (TAKES ROW 1)
        button_frame = ttk.Frame(self.frame)
        button_frame.grid(row=1, column=0, sticky="ew") # Use sticky="ew" to span the width
        
        # Clear button
        clear_button = ttk.Button(button_frame, text="Clear Log", command=self.clear_log, width=10)
        clear_button.pack(side="left", padx=(0, 5))
        
        # Save button
        save_button = ttk.Button(button_frame, text="Save Log", command=self.save_log, width=10)
        save_button.pack(side="left")
        
        # Configure tags for different event types
        self.text_widget.tag_config("SYSTEM", foreground="blue")
        self.text_widget.tag_config("INFO", foreground="green")
        self.text_widget.tag_config("WARNING", foreground="orange")
        self.text_widget.tag_config("ERROR", foreground="red")
        self.text_widget.tag_config("DISPATCH", foreground="purple")
        self.text_widget.tag_config("COMPLETE", foreground="darkgreen")
    
    def log_event(self, event_type, message, process_id=None):
        """Log an event with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        if process_id:
            log_entry = f"[{timestamp}] [{event_type}] {process_id}: {message}\n"
        else:
            log_entry = f"[{timestamp}] [{event_type}] {message}\n"
        
        # Insert with appropriate tag
        self.text_widget.insert(tk.END, log_entry, event_type)
        self.text_widget.see(tk.END)  # Auto-scroll to bottom
        
        # Limit log size to 1000 lines
        line_count = int(self.text_widget.index('end-1c').split('.')[0])
        if line_count > 1000:
            self.text_widget.delete(1.0, f"{line_count-500}.0")
    
    def clear_log(self):
        """Clear the event log"""
        self.text_widget.delete(1.0, tk.END)
    
    def save_log(self):
        """Save event log to file"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"event_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )
        
        if not filename:
            return
        
        try:
            with open(filename, 'w') as f:
                f.write(self.text_widget.get(1.0, tk.END))
            
            messagebox.showinfo("Save Successful", f"Event log saved to:\n{filename}")
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save event log: {str(e)}")