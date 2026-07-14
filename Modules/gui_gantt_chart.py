import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from datetime import datetime
import tempfile
import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader


class GanttChartWidget:
    
    def __init__(self, parent, gui):
        self.frame = ttk.LabelFrame(parent, text="Gantt Chart", padding=10)
        self.gui = gui
        
        # Don't auto-size - size will be set by main.py
        self.frame.pack_propagate(False)
        
        # Configure grid weights like EventLog
        self.frame.grid_rowconfigure(0, weight=1)  # Chart area expands
        self.frame.grid_rowconfigure(1, weight=0)  # Button frame fixed
        self.frame.grid_columnconfigure(0, weight=1)
        
        # Create matplotlib figure - SMALLER SIZE
        self.figure = Figure(figsize=(3, 1.2), dpi=100, facecolor='#f9f9f9')
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor('#f9f9f9')
        
        # 1. Create canvas (TAKES ROW 0 AND EXPANDS)
        self.canvas = FigureCanvasTkAgg(self.figure, self.frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew", padx=0, pady=(0, 5))
        
        # 2. Button frame (TAKES ROW 1) - EXACTLY LIKE EVENT LOG
        button_frame = ttk.Frame(self.frame)
        button_frame.grid(row=1, column=0, sticky="ew")
        
        # Save Chart button - SMALLER SIZE
        self.save_button = ttk.Button(
            button_frame,
            text="Save",
            command=self.export_gantt_chart,
            width=6
        )
        self.save_button.pack(side="right", padx=(0, 5))
        
        # Initialize empty chart
        self.clear_chart()
        
        # Store Gantt data
        self.gantt_data = []
    
    def update_chart(self, gantt_data):
        """Update the Gantt chart - ONE CONTINUOUS BOX PER PROCESS"""
        if not gantt_data:
            self.clear_chart()
            return
        
        try:
            self.gantt_data = gantt_data
            self.ax.clear()
            
            if not gantt_data:
                return
            
            # ================================================================
            # CRITICAL FIX: Merge all execution segments for each process
            # ================================================================
            
            # First, group all execution segments by process
            process_executions = {}
            for entry in gantt_data:
                process_id = entry['process']
                color = entry.get('color', '#3498db')
                
                if process_id not in process_executions:
                    process_executions[process_id] = {
                        'segments': [],
                        'color': color
                    }
                
                process_executions[process_id]['segments'].append({
                    'start': entry['start'],
                    'end': entry['end']
                })
            
            # Merge segments for each process to find overall start and end
            merged_processes = {}
            for process_id, data in process_executions.items():
                segments = data['segments']
                
                # Sort segments by start time
                segments.sort(key=lambda x: x['start'])
                
                # Merge overlapping or adjacent segments
                merged_segments = []
                current_start = segments[0]['start']
                current_end = segments[0]['end']
                
                for segment in segments[1:]:
                    # If segments overlap or are adjacent (within 0.01), merge them
                    if segment['start'] <= current_end + 0.01:
                        # Extend the current segment
                        current_end = max(current_end, segment['end'])
                    else:
                        # Save current segment and start new one
                        merged_segments.append({
                            'start': current_start,
                            'end': current_end
                        })
                        current_start = segment['start']
                        current_end = segment['end']
                
                # Add the last segment
                merged_segments.append({
                    'start': current_start,
                    'end': current_end
                })
                
                # For each merged segment, create a single box
                merged_processes[process_id] = {
                    'segments': merged_segments,
                    'color': data['color']
                }
            
            # Sort processes by their first start time for consistent display
            sorted_processes = sorted(
                merged_processes.items(),
                key=lambda x: x[1]['segments'][0]['start']
            )
            
            # Draw on single timeline (y=0)
            y_pos = 0
            
            # Find maximum time
            max_time = 0
            for process_id, data in merged_processes.items():
                for segment in data['segments']:
                    max_time = max(max_time, segment['end'])
            
            # Draw ONE BOX for each process (may have multiple segments if truly separate)
            process_positions = {}  # Track where to draw each process
            for i, (process_id, data) in enumerate(sorted_processes):
                color = data['color']
                
                # Draw each merged segment as a single box
                for segment in data['segments']:
                    start = segment['start']
                    end = segment['end']
                    duration = end - start
                    
                    if duration > 0:
                        # Draw ONE SOLID BAR from start to end
                        self.ax.barh(y_pos, duration, left=start, height=0.2, 
                                    color=color, edgecolor='black', linewidth=1, alpha=0.9)
                        
                        # Add process ID in center of bar
                        mid_x = start + duration / 2
                        self.ax.text(mid_x, y_pos, process_id, 
                                    ha='center', va='center', fontsize=6, 
                                    color='white', fontweight='bold')
                        
                        # Add start time label (only if it's the first segment for this process)
                        if segment == data['segments'][0]:
                            self.ax.text(start, y_pos + 0.15, f"{start:.1f}", 
                                        ha='center', va='bottom', fontsize=4.5, 
                                        color='#333', fontweight='bold')
                        
                        # Add end time label (only if it's the last segment for this process)
                        if segment == data['segments'][-1]:
                            self.ax.text(end, y_pos + 0.15, f"{end:.1f}", 
                                        ha='center', va='bottom', fontsize=4.5, 
                                        color='#333', fontweight='bold')
            
            # Configure axes - REMOVE BOTTOM TIMELINE
            self.ax.set_yticks([y_pos])
            self.ax.set_yticklabels(['CPU'], fontsize=7, fontweight='bold')
            self.ax.set_ylabel("")
            
            # Remove X-axis label and ticks
            self.ax.set_xlabel("")
            self.ax.set_xticks([])
            
            # Hide X-axis line
            self.ax.spines['bottom'].set_visible(False)
            
            # Add title - SMALLER FONT, adjusted position
            if self.gui.scheduler:
                algorithm = self.gui.scheduler.algorithm
                self.ax.set_title(f"{algorithm} Scheduling (Total: {max_time:.2f}s)", 
                                 fontsize=7, fontweight='bold', pad=3)
            else:
                self.ax.set_title("CPU Scheduling", 
                                 fontsize=7, fontweight='bold', pad=3)
            
            # Set axis limits - TIGHTER VERTICAL SPACE with smaller bars
            self.ax.set_xlim(-0.5, max_time + 0.5)
            self.ax.set_ylim(-0.15, 0.25)  # Reduced vertical space
            
            # Remove grid
            self.ax.grid(False)
            
            # Add quantum markers for RR (but show as ONE box per process)
            if self.gui.scheduler and self.gui.scheduler.algorithm == 'RR':
                quantum = self.gui.scheduler.quantum
                time_markers = []
                current_time = quantum
                while current_time <= max_time:
                    time_markers.append(current_time)
                    current_time += quantum
                
                # Draw quantum boundaries as faint dotted lines
                for marker in time_markers:
                    self.ax.axvline(x=marker, color='gray', linestyle=':', alpha=0.3, linewidth=0.3)
            
            # Adjust layout - COMPACT SIZE with more space for text
            self.figure.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.15)
            self.canvas.draw()
            
        except Exception as e:
            print(f"Error updating Gantt chart: {e}")
    
    def clear_chart(self):
        """Clear the Gantt chart"""
        self.ax.clear()
        self.ax.set_facecolor('#f9f9f9')
        self.ax.set_xlabel("")
        self.ax.set_xticks([])
        self.ax.spines['bottom'].set_visible(False)
        self.ax.set_title("CPU Scheduling", fontsize=7, fontweight='bold', pad=3)
        self.ax.set_yticks([])
        self.ax.text(0.5, 0.5, "No execution data yet", 
                    ha='center', va='center', transform=self.ax.transAxes,
                    fontsize=8, color='#888')
        self.figure.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.15)
        self.canvas.draw()
    
    def export_gantt_chart(self):
        """Export Gantt chart as PNG or PDF with statistics"""
        if not self.gantt_data:
            messagebox.showwarning("No Data", "No Gantt chart data to export.")
            return
        
        file_types = [
            ("PDF files", "*.pdf"),
            ("PNG files", "*.png"),
            ("JPEG files", "*.jpg"),
            ("All files", "*.*")
        ]
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=file_types,
            initialfile=f"gantt_chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
        
        if not filename:
            return
        
        try:
            if filename.lower().endswith('.pdf'):
                self._export_as_pdf(filename)
            else:
                self._export_as_image(filename)
            
            self.gui.event_log.log_event("SYSTEM", f"Gantt chart exported to {filename}")
            messagebox.showinfo("Export Successful", f"Gantt chart saved to:\n{filename}")
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export Gantt chart: {str(e)}")
            self.gui.event_log.log_event("ERROR", f"Export failed: {str(e)}")
    
    def _export_as_pdf(self, filename):
        """Export Gantt chart as PDF with statistics"""
        # Save the figure as PNG first
        temp_png = tempfile.mktemp(suffix='.png')
        self.figure.savefig(temp_png, dpi=300, bbox_inches='tight', facecolor='white')
        
        # Create PDF
        pdf_canvas = canvas.Canvas(filename, pagesize=letter)
        width, height = letter
        
        # Add title
        pdf_canvas.setFont("Helvetica-Bold", 16)
        pdf_canvas.drawString(50, height - 50, "CPU Scheduling Gantt Chart")
        
        # Add metadata
        pdf_canvas.setFont("Helvetica", 10)
        if self.gui.scheduler:
            algorithm = self.gui.scheduler.algorithm
            total_time = self.gui.scheduler.current_time if hasattr(self.gui.scheduler, 'current_time') else 0
            pdf_canvas.drawString(50, height - 80, f"Algorithm: {algorithm}")
            pdf_canvas.drawString(50, height - 95, f"Simulation Time: {total_time:.2f}s")
            if algorithm == 'RR':
                quantum = self.gui.scheduler.quantum
                pdf_canvas.drawString(50, height - 110, f"Time Quantum: {quantum}")
        
        pdf_canvas.drawString(50, height - 125, f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Add the image
        img = ImageReader(temp_png)
        img_width, img_height = img.getSize()
        scale = min((width - 100) / img_width, (height - 200) / img_height)
        
        y_pos_img = height - 200 - (img_height * scale)
        pdf_canvas.drawImage(
            img,
            50,
            y_pos_img,
            width=img_width * scale,
            height=img_height * scale
        )
        
        # Add summary statistics if available
        y_pos = y_pos_img - 20
        pdf_canvas.setFont("Helvetica-Bold", 12)
        pdf_canvas.drawString(50, y_pos, "Summary Statistics:")
        
        pdf_canvas.setFont("Helvetica", 10)
        y_pos -= 20
        
        if self.gui.scheduler:
            stats = self.gui.scheduler.get_statistics()
            stats_to_show = [
                ("Total Processes", stats.get('TotalProcesses', 0)),
                ("Completed Processes", stats.get('CompletedProcesses', 0)),
                ("Average Waiting Time", f"{stats.get('AverageWaitingTime', 0):.2f}s"),
                ("Average Turnaround Time", f"{stats.get('AverageTurnaroundTime', 0):.2f}s"),
                ("Average Response Time", f"{stats.get('AverageResponseTime', 0):.2f}s"),
                ("Throughput", f"{stats.get('Throughput', 0):.2f} processes/s"),
                ("CPU Utilization", f"{stats.get('CPUUtilization', 0):.1f}%"),
                ("Context Switches", stats.get('TotalContextSwitches', 0))
            ]
            
            for label, value in stats_to_show:
                if y_pos < 50:
                    pdf_canvas.showPage()
                    pdf_canvas.setFont("Helvetica", 10)
                    y_pos = height - 50
                
                pdf_canvas.drawString(50, y_pos, f"{label}: {value}")
                y_pos -= 15
        
        pdf_canvas.save()
        
        # Clean up temp file
        try:
            os.remove(temp_png)
        except:
            pass
    
    def _export_as_image(self, filename):
        """Export Gantt chart as image (PNG, JPG)"""
        self.figure.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')