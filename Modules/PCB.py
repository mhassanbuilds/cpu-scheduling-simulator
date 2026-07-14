import colorsys
import random

class PCB:
    """Process Control Block"""
    
    # Process states
    STATE_NEW = "NEW"
    STATE_READY = "READY"
    STATE_RUNNING = "RUNNING"
    STATE_WAITING = "WAITING"
    STATE_TERMINATED = "TERMINATED"
    
    def __init__(self, process_id, arrival_time=0, burst_time=1, priority=1, io_requests=None):
        # Basic process information
        self.process_id = process_id
        self.arrival_time = arrival_time
        self.burst_time = burst_time
        self.priority = priority
        self.io_requests = io_requests or []
        
        # Current state
        self.state = self.STATE_NEW
        
        # Execution tracking
        self.remaining_time = burst_time
        self.execution_time = 0
        self.start_time = None  # Time when process first started execution
        self.finish_time = None
        self.response_time = None
        
        # Performance metrics
        self.waiting_time = 0
        self.turnaround_time = 0
        
        # Queue information (for MLQ)
        self.queue_level = 0
        
        # Context switch count
        self.context_switches = 0
        
        # Execution history for Gantt chart
        self.execution_history = []
        
        # OS-related info (for real OS processes)
        self.os_pid = None
        self.os_name = None
        self.os_cpu_percent = 0
        self.os_memory_percent = 0
        
        # Visualization
        self.color = self._generate_color()
    
    def _generate_color(self):
        """Generate a consistent color based on process ID"""
        # Use hash of process ID to generate consistent color
        hash_val = hash(self.process_id) % 1000
        hue = (hash_val / 1000.0) * 0.8  # Limit hue range for better colors
        
        # Convert HSV to RGB
        rgb = colorsys.hsv_to_rgb(hue, 0.7, 0.9)
        
        # Convert to hex
        return '#{:02x}{:02x}{:02x}'.format(
            int(rgb[0] * 255),
            int(rgb[1] * 255),
            int(rgb[2] * 255)
        )
    
    def update_state(self, new_state, timestamp=None):
        """Update process state with optional timestamp"""
        old_state = self.state
        self.state = new_state
        
        # Record start time when process first enters RUNNING state
        if new_state == self.STATE_RUNNING and self.start_time is None:
            self.start_time = timestamp
        
        # Record finish time when process terminates
        if new_state == self.STATE_TERMINATED:
            self.finish_time = timestamp
        
        return old_state
    
    def update_remaining_time(self, execution_time, current_time=None):
        """Update remaining time after execution"""
        if execution_time > 0:
            self.remaining_time = max(0, self.remaining_time - execution_time)
            self.execution_time += execution_time
            
            # Record execution in history
            if current_time is not None:
                start_execution = current_time - execution_time
                self.execution_history.append([start_execution, current_time])
        
        return self.remaining_time
    
    def get_progress_percentage(self):
        """Get execution progress percentage"""
        if self.burst_time <= 0:
            return 0
        return ((self.burst_time - self.remaining_time) / self.burst_time) * 100
    
    def is_completed(self):
        """Check if process is completed"""
        return self.state == self.STATE_TERMINATED or self.remaining_time <= 0
    
    def is_running(self):
        """Check if process is running"""
        return self.state == self.STATE_RUNNING
    
    def is_ready(self):
        """Check if process is ready"""
        return self.state == self.STATE_READY
    
    def reset_for_resimulation(self):
        """Reset PCB for new simulation"""
        self.state = self.STATE_NEW
        self.remaining_time = self.burst_time
        self.execution_time = 0
        self.start_time = None  # Reset start time
        self.finish_time = None
        self.response_time = None
        self.waiting_time = 0
        self.turnaround_time = 0
        self.context_switches = 0
        self.execution_history = []
        self.queue_level = 0
    
    def to_dict(self):
        """Convert PCB to dictionary for GUI display"""
        return {
            'ProcessID': self.process_id,
            'PID': self.os_pid if self.os_pid else 'N/A',
            'State': self.state,
            'ArrivalTime': self.arrival_time,
            'StartTime': self.start_time,  # Include start time
            'BurstTime': self.burst_time,
            'RemainingTime': self.remaining_time,
            'Priority': self.priority,
            'QueueLevel': self.queue_level,
            'WaitingTime': self.waiting_time,
            'ResponseTime': self.response_time,
            'CompletionTime': self.finish_time,
            'TurnaroundTime': self.turnaround_time,
            'Color': self.color,
            'ExecutionHistory': self.execution_history,
            'ContextSwitches': self.context_switches
        }
    
    def __str__(self):
        """String representation of PCB"""
        start_time_str = f"{self.start_time:.1f}" if self.start_time is not None else "N/A"
        return (f"PCB[{self.process_id}]: "
                f"State={self.state}, "
                f"Arrival={self.arrival_time:.1f}, "
                f"Burst={self.burst_time:.1f}, "
                f"Remaining={self.remaining_time:.1f}, "
                f"Priority={self.priority}, "
                f"Start={start_time_str}, "
                f"Finish={self.finish_time if self.finish_time else 'N/A'}")
    
    def __repr__(self):
        return self.__str__()