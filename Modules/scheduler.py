import heapq
from collections import deque, defaultdict
import time
from .PCB import PCB


class CPUScheduler:
    
    def __init__(self, algorithm='FCFS', quantum=2, num_queues=3, 
                 time_scale=1.0, event_callback=None):
        self.algorithm = algorithm.upper()
        self.quantum = quantum
        self.num_queues = num_queues
        self.time_scale = time_scale  # For simulation speed
        
        self.ready_queue = deque()  # For FCFS, RR
        self.priority_queues = [deque() for _ in range(num_queues)]  # For MLQ
        self.sjf_queue = []  # For SJF (min-heap)
        self.priority_heap = []  # For Priority (min-heap)
        
        # Arrival queue for processes not yet arrived
        self.arrival_queue = []  # Min-heap: (arrival_time, process_id, pcb)
        self.processes = []  # All processes (including not yet arrived)
        
        # Current process
        self.current_process = None
        self.current_queue = None
        self.quantum_used = 0
        self.last_dispatch_time = 0  # Track when current process started
        
        # Process lists
        self.completed_processes = []
        self.waiting_processes = []
        
        # Time tracking
        self.current_time = 0
        self.idle_time = 0
        self.last_update_time = time.time()
        
        # Statistics
        self.total_context_switches = 0
        self.cpu_utilization = 0
        
        # Event system for GUI
        self.event_callback = event_callback
        self.events = []
        
        # Gantt chart data - FIXED: Proper handling for RR
        self.gantt_data = []
        self.last_gantt_entry = None
    
    def emit_event(self, event_type, process, details=""):
        """Emit event for GUI updates"""
        event = {
            'timestamp': self.current_time,
            'type': event_type,
            'process_id': process.process_id if process else None,
            'process_state': process.state if process else None,
            'details': details,
            'scheduler_time': time.time()
        }
        
        self.events.append(event)
        
        if self.event_callback:
            self.event_callback(event)
    
    # ------------------- Queue Management -------------------
    
    def initialize_queues(self, algorithm=None):
        """Initialize queues based on algorithm"""
        if algorithm:
            self.algorithm = algorithm.upper()
        
        # Clear all queues
        self.ready_queue.clear()
        for q in self.priority_queues:
            q.clear()
        self.sjf_queue.clear()
        self.priority_heap.clear()
        
        # Reset current process
        self.current_process = None
        self.current_queue = None
        self.quantum_used = 0
        self.last_dispatch_time = 0
        
        self.emit_event('QUEUES_INITIALIZED', None, 
                       f"Algorithm: {self.algorithm}, Quantum: {self.quantum}")
    
    def add_process(self, pcb):
        """Add a new process to arrival queue"""
        # Store in arrival queue sorted by arrival time
        heapq.heappush(self.arrival_queue, (pcb.arrival_time, pcb.process_id, pcb))
        self.processes.append(pcb)
        
        self.emit_event('PROCESS_CREATED', pcb, 
                       f"Created with arrival time: {pcb.arrival_time}")
    
    def handle_arrivals(self):
        """Handle process arrivals at current time - move from arrival queue to ready queue"""
        arrived = []
        
        # Check all processes in arrival queue that should have arrived by now
        while self.arrival_queue and self.arrival_queue[0][0] <= self.current_time:
            arrival_time, pid, pcb = heapq.heappop(self.arrival_queue)
            
            # Only add if not already in ready state
            if pcb.state == PCB.STATE_NEW:
                pcb.update_state(PCB.STATE_READY, self.current_time)
                
                # Add to appropriate ready queue based on algorithm
                if self.algorithm == 'SJF':
                    heapq.heappush(self.sjf_queue, (pcb.burst_time, pcb.arrival_time, pcb.process_id, pcb))
                elif self.algorithm == 'PRIORITY':
                    heapq.heappush(self.priority_heap, (pcb.priority, pcb.arrival_time, pcb.process_id, pcb))
                elif self.algorithm == 'MLQ':
                    # MLQ: Assign processes to queues based on priority
                    if pcb.priority <= 3:  # High priority -> Queue 0 (RR)
                        queue_idx = 0
                    elif pcb.priority <= 6:  # Medium priority -> Queue 1 (SJF)
                        queue_idx = 1
                    else:  # Low priority -> Queue 2 (FCFS)
                        queue_idx = 2
                    
                    pcb.queue_level = queue_idx
                    self.priority_queues[queue_idx].append(pcb)
                else:  # FCFS, RR
                    self.ready_queue.append(pcb)
                
                arrived.append(pcb)
                self.emit_event('PROCESS_ARRIVED', pcb, 
                              f"Arrived at time {self.current_time:.2f}")
        
        return arrived
    
    # ------------------- Process Selection -------------------
    
    def get_next_process(self):
        """Get next process based on scheduling algorithm"""
        # Always check for new arrivals first
        self.handle_arrivals()
        
        if self.algorithm == 'FCFS':
            if self.ready_queue:
                return self.ready_queue.popleft()
        
        elif self.algorithm == 'SJF':
            if self.sjf_queue:
                _, _, _, pcb = heapq.heappop(self.sjf_queue)
                return pcb
        
        elif self.algorithm == 'PRIORITY':
            if self.priority_heap:
                _, _, _, pcb = heapq.heappop(self.priority_heap)
                return pcb
        
        elif self.algorithm == 'RR':
            if self.ready_queue:
                return self.ready_queue.popleft()
        
        elif self.algorithm == 'MLQ':
            # Check queues from highest to lowest priority (0 -> 1 -> 2)
            for i in range(self.num_queues):
                if self.priority_queues[i]:
                    self.current_queue = i
                    
                    # Queue 0: RR - get from front of deque
                    if i == 0:
                        return self.priority_queues[i].popleft()
                    
                    # Queue 1: SJF/Priority - sort by burst time and get smallest
                    elif i == 1:
                        # Sort queue by burst time (SJF)
                        if self.priority_queues[i]:
                            # Convert deque to list, sort by burst time
                            sorted_queue = sorted(self.priority_queues[i], key=lambda p: p.burst_time)
                            # Get the process with smallest burst time
                            next_pcb = sorted_queue[0]
                            # Remove it from the deque
                            self.priority_queues[i] = deque([p for p in self.priority_queues[i] if p.process_id != next_pcb.process_id])
                            return next_pcb
                    
                    # Queue 2: FCFS - get from front of deque
                    elif i == 2:
                        return self.priority_queues[i].popleft()
        
        return None
    
    def reinsert_process(self, pcb, preempted=False):
        """Reinsert process back to queue (for preemption)"""
        if pcb.is_completed():
            return
        
        if preempted:
            pcb.context_switches += 1
            self.total_context_switches += 1
        
        pcb.update_state(PCB.STATE_READY)
        
        if self.algorithm == 'RR':
            self.ready_queue.append(pcb)
        elif self.algorithm == 'MLQ':
            # For MLQ: Reinsert based on original queue assignment
            # Only move to higher queue if aging threshold is met
            if preempted and pcb.waiting_time > 10:  # Aging threshold
                pcb.queue_level = max(0, pcb.queue_level - 1)
                pcb.priority = max(1, pcb.priority - 1)
            
            # Reinsert to appropriate queue based on queue_level
            if pcb.queue_level == 0:  # Queue 0: RR - append to back
                self.priority_queues[pcb.queue_level].append(pcb)
            elif pcb.queue_level == 1:  # Queue 1: SJF - append normally (will be sorted when selected)
                self.priority_queues[pcb.queue_level].append(pcb)
            elif pcb.queue_level == 2:  # Queue 2: FCFS - append to back
                self.priority_queues[pcb.queue_level].append(pcb)
        
        self.emit_event('PROCESS_REINSERTED', pcb, 
                       "Preempted" if preempted else "Requeued")
    
    # ------------------- Execution Management -------------------
    
    def calculate_run_time(self, pcb):
        """Calculate how long process should run"""
        if self.algorithm == 'RR':
            return min(self.quantum, pcb.remaining_time)
        elif self.algorithm == 'MLQ':
            # Different quanta for different queues
            # Queue 0: RR with quantum 2
            # Queue 1: SJF (non-preemptive, runs to completion)
            # Queue 2: FCFS (non-preemptive, runs to completion)
            if self.current_queue == 0:
                quantum = 2  # Fixed quantum for RR queue
                return min(quantum, pcb.remaining_time)
            else:
                return pcb.remaining_time  # Non-preemptive for queues 1 and 2
        else:
            return pcb.remaining_time  # Non-preemptive
    
    def should_preempt(self):
        """Check if current process should be preempted"""
        if self.algorithm == 'RR':
            return self.quantum_used >= self.quantum
        
        elif self.algorithm == 'MLQ':
            if self.current_queue is not None:
                # Only Queue 0 (RR) is preemptive with quantum 2
                if self.current_queue == 0:
                    return self.quantum_used >= 2
                # Queues 1 and 2 are non-preemptive
                return False
        
        return False
    
    def update_time(self, time_elapsed):
        """Update simulation time with proper process tracking - FIXED"""
        # Update current time
        previous_time = self.current_time
        self.current_time += time_elapsed
        
        # Update waiting times for all ready processes
        self._update_waiting_times(time_elapsed)
        
        # If CPU is idle, update idle time and check arrivals
        if not self.current_process:
            self.idle_time += time_elapsed
            self.handle_arrivals()
            return
        
        # Get current process
        pcb = self.current_process
        
        # Calculate execution time based on actual elapsed time
        execution_time = min(time_elapsed, pcb.remaining_time)
        
        # FIXED: Ensure we don't exceed quantum for RR/MLQ
        if self.algorithm in ['RR', 'MLQ']:
            if self.current_queue == 0 or self.algorithm == 'RR':
                time_until_preempt = self.quantum - self.quantum_used
                execution_time = min(execution_time, time_until_preempt)
        
        # Update process metrics
        if execution_time > 0:
            # Update remaining time and execution time
            pcb.remaining_time -= execution_time
            pcb.execution_time += execution_time
            
            # Update quantum used for RR/MLQ
            self.quantum_used += execution_time
            
            # Track execution history
            self._record_execution_history(pcb, previous_time, execution_time)
            
            # Update Gantt chart - FIXED: Proper handling for RR
            self._update_gantt_chart(pcb, previous_time, execution_time)
        
        # Check if process completed
        if pcb.remaining_time <= 0:
            self._complete_process(pcb)
            self.current_process = None
            self.quantum_used = 0
            self.last_dispatch_time = 0
            self.current_queue = None
        # Check for preemption (RR/MLQ) - FIXED: Check after execution
        elif self.should_preempt():
            self._preempt_current_process()
        
        # Handle new arrivals
        self.handle_arrivals()
    
    def _record_execution_history(self, pcb, start_time, execution_time):
        """Record execution history for a process"""
        if execution_time <= 0:
            return
        
        end_time = start_time + execution_time
        
        # If no history or last entry is closed, start new entry
        if not pcb.execution_history or pcb.execution_history[-1][1] is not None:
            pcb.execution_history.append([start_time, end_time])
        else:
            # Extend last entry
            pcb.execution_history[-1][1] = end_time
    
    def _update_waiting_times(self, time_elapsed):
        """Update waiting times for all processes not currently running"""
        # Update for processes in ready state
        for pcb in self.processes:
            if (pcb.state == PCB.STATE_READY and 
                pcb != self.current_process and
                pcb.arrival_time <= self.current_time):
                pcb.waiting_time += time_elapsed
    
    def _update_gantt_chart(self, pcb, start_time, execution_time):
        """Update Gantt chart data - FIXED: Proper handling for RR"""
        if not pcb or execution_time <= 0:
            return
        
        end_time = start_time + execution_time
        
        # For RR, always create new entries to show quantum boundaries
        if self.algorithm == 'RR' and self.current_process:
            # Finalize previous entry if it exists
            if self.last_gantt_entry:
                self.gantt_data.append(self.last_gantt_entry.copy())
            
            # Start new entry for this quantum
            self.last_gantt_entry = {
                'process': pcb.process_id,
                'start': start_time,
                'end': end_time,
                'color': pcb.color,
                'queue': self.current_queue if self.algorithm == 'MLQ' else None
            }
        else:
            # For other algorithms, merge consecutive executions
            should_merge = False
            
            if self.last_gantt_entry:
                # Check if this is a continuation of the same process
                if (self.last_gantt_entry['process'] == pcb.process_id and
                    abs(self.last_gantt_entry['end'] - start_time) < 0.01):
                    should_merge = True
            
            if should_merge:
                # Extend existing entry (merge consecutive executions)
                self.last_gantt_entry['end'] = end_time
            else:
                # Finalize previous entry if it exists
                if self.last_gantt_entry:
                    self.gantt_data.append(self.last_gantt_entry.copy())
                
                # Start new entry for different process
                self.last_gantt_entry = {
                    'process': pcb.process_id,
                    'start': start_time,
                    'end': end_time,
                    'color': pcb.color,
                    'queue': self.current_queue if self.algorithm == 'MLQ' else None
                }
    
    def finalize_gantt_entry(self):
        """Finalize the current Gantt entry - call this when process is preempted or completed"""
        if self.last_gantt_entry:
            # Make sure the entry is complete
            if self.last_gantt_entry['end'] > self.last_gantt_entry['start']:
                self.gantt_data.append(self.last_gantt_entry.copy())
            self.last_gantt_entry = None
    
    def dispatch_process(self, pcb):
        """Dispatch a process to CPU"""
        if not pcb or pcb.is_completed():
            return False
        
        # Ensure process has arrived
        if pcb.arrival_time > self.current_time:
            return False
        
        # Set as current process
        self.current_process = pcb
        self.quantum_used = 0
        self.last_dispatch_time = self.current_time
        
        # CRITICAL: Set start time if not already set (first time process runs)
        if pcb.start_time is None:
            pcb.start_time = self.current_time
        
        # Update PCB state - let dispatcher handle timing
        pcb.update_state(PCB.STATE_RUNNING, self.current_time)
        
        # Calculate response time (first time process runs)
        if pcb.response_time is None:
            pcb.response_time = max(0, self.current_time - pcb.arrival_time)
        
        self.emit_event('PROCESS_DISPATCHED', pcb, "Dispatched to CPU")
        return True
    
    def _preempt_current_process(self):
        """Preempt current process - FIXED: Proper quantum handling"""
        if self.current_process:
            # Save current process
            preempted_pcb = self.current_process
            
            # Finalize Gantt entry BEFORE reinserting
            self.finalize_gantt_entry()
            
            # Reinsert to queue
            self.reinsert_process(preempted_pcb, preempted=True)
            
            # Reset current process tracking
            self.current_process = None
            self.quantum_used = 0
            self.last_dispatch_time = 0
            self.current_queue = None
    
    def _complete_process(self, pcb):
        """Complete a process with proper metrics calculation - FIXED"""
        if pcb in self.completed_processes:
            return
        
        # Set finish time
        pcb.finish_time = self.current_time
        
        # Calculate times
        self.calculate_process_times(pcb)
        
        # Update state
        pcb.update_state(PCB.STATE_TERMINATED, pcb.finish_time)
        
        # Add to completed list
        self.completed_processes.append(pcb)
        
        # Finalize Gantt entry
        self.finalize_gantt_entry()
        
        # Emit event
        self.emit_event('PROCESS_COMPLETED', pcb, 
                       f"Turnaround: {pcb.turnaround_time:.2f}, "
                       f"Waiting: {pcb.waiting_time:.2f}")
    
    def has_pending_arrivals(self):
        """Check if there are processes that haven't arrived yet"""
        return len(self.arrival_queue) > 0
    
    def get_next_arrival_time(self):
        """Get the next arrival time"""
        if self.arrival_queue:
            return self.arrival_queue[0][0]
        return float('inf')
    
    # ------------------- Utility Methods -------------------
    
    def get_all_ready_processes(self):
        """Get all processes in ready state"""
        ready_processes = []
        
        if self.algorithm in ['FCFS', 'RR']:
            ready_processes.extend(list(self.ready_queue))
        elif self.algorithm == 'SJF':
            ready_processes.extend([pcb for _, _, _, pcb in self.sjf_queue])
        elif self.algorithm == 'PRIORITY':
            ready_processes.extend([pcb for _, _, _, pcb in self.priority_heap])
        elif self.algorithm == 'MLQ':
            for queue in self.priority_queues:
                ready_processes.extend(list(queue))
        
        return ready_processes
    
    def get_process_by_id(self, process_id):
        """Get process by ID"""
        for pcb in self.processes:
            if pcb.process_id == process_id:
                return pcb
        return None
    
    def is_simulation_complete(self):
        """Check if simulation is complete"""
        # All processes are either completed or haven't arrived yet
        for pcb in self.processes:
            if pcb.arrival_time <= self.current_time and not pcb.is_completed():
                return False
        
        return self.current_process is None and not self.arrival_queue
    
    def get_statistics(self):
        """Get accurate statistics"""
        # Ensure all times are calculated
        for pcb in self.completed_processes:
            self.calculate_process_times(pcb)
        
        if not self.completed_processes:
            return {}
        
        n = len(self.completed_processes)
        total_time = max(0.01, self.current_time)
        
        # Calculate averages
        waiting_times = [p.waiting_time for p in self.completed_processes]
        turnaround_times = [p.turnaround_time for p in self.completed_processes]
        response_times = [p.response_time for p in self.completed_processes 
                         if p.response_time is not None]
        
        avg_wait = sum(waiting_times) / n if n > 0 else 0
        avg_turn = sum(turnaround_times) / n if n > 0 else 0
        avg_resp = sum(response_times) / len(response_times) if response_times else 0
        
        # Calculate CPU utilization
        busy_time = total_time - self.idle_time
        cpu_util = (busy_time / total_time * 100) if total_time > 0 else 0
        
        stats = {
            'Algorithm': self.algorithm,
            'TotalProcesses': len(self.processes),
            'CompletedProcesses': n,
            'CurrentTime': round(self.current_time, 2),
            'CPUUtilization': round(cpu_util, 2),
            'AverageWaitingTime': round(avg_wait, 2),
            'AverageTurnaroundTime': round(avg_turn, 2),
            'AverageResponseTime': round(avg_resp, 2),
            'TotalContextSwitches': self.total_context_switches,
            'Quantum': self.quantum if self.algorithm in ['RR', 'MLQ'] else 'N/A',
            'Throughput': round(n / total_time, 2) if total_time > 0 else 0
        }
        
        return stats
    
    def get_gantt_data(self):
        """Get formatted Gantt chart data - Returns merged executions"""
        # Add any pending Gantt entry
        if self.last_gantt_entry:
            self.gantt_data.append(self.last_gantt_entry.copy())
            self.last_gantt_entry = None
        
        return self.gantt_data
    
    def get_queue_snapshots(self):
        """Get snapshot of all queues for GUI"""
        snapshots = {}
        
        if self.algorithm in ['FCFS', 'RR']:
            snapshots['ready_queue'] = [p.to_dict() for p in self.ready_queue]
        elif self.algorithm == 'SJF':
            snapshots['sjf_queue'] = [pcb.to_dict() for _, _, _, pcb in self.sjf_queue]
        elif self.algorithm == 'PRIORITY':
            snapshots['priority_queue'] = [pcb.to_dict() for _, _, _, pcb in self.priority_heap]
        elif self.algorithm == 'MLQ':
            for i, queue in enumerate(self.priority_queues):
                snapshots[f'queue_{i}'] = [p.to_dict() for p in queue]
        
        return snapshots
    
    def reset_simulation(self):
        """Reset scheduler for new simulation"""
        # Reset all processes
        for pcb in self.processes:
            pcb.reset_for_resimulation()
        
        # Clear all data structures
        self.initialize_queues()
        self.arrival_queue.clear()
        self.processes.clear()
        self.completed_processes.clear()
        self.gantt_data.clear()
        self.events.clear()
        
        # Reset counters
        self.current_time = 0
        self.idle_time = 0
        self.total_context_switches = 0
        self.cpu_utilization = 0
        self.last_dispatch_time = 0
        self.last_gantt_entry = None
        
        self.emit_event('SIMULATION_RESET', None, "New simulation ready")
    
    def calculate_process_times(self, pcb):
        """Calculate and verify process times"""
        if pcb.is_completed():
            # Ensure finish time is set
            if pcb.finish_time is None:
                pcb.finish_time = self.current_time
            
            # Calculate turnaround time
            pcb.turnaround_time = max(0, pcb.finish_time - pcb.arrival_time)
            
            # Calculate waiting time (turnaround - original burst time)
            pcb.waiting_time = max(0, pcb.turnaround_time - pcb.burst_time)
            
            # Calculate response time if not set
            if pcb.response_time is None and pcb.start_time is not None:
                pcb.response_time = max(0, pcb.start_time - pcb.arrival_time)
        
        return pcb

    def validate_process_times(self):
        """Validate time calculations for all processes"""
        issues = []
        
        for pcb in self.processes:
            if pcb.is_completed():
                # Check all required times exist
                required_times = ['start_time', 'finish_time', 'arrival_time']
                for time_name in required_times:
                    if getattr(pcb, time_name) is None:
                        issues.append(f"Process {pcb.process_id}: Missing {time_name}")
                
                if pcb.start_time is not None and pcb.finish_time is not None:
                    # Response time validation
                    expected_response = max(0, pcb.start_time - pcb.arrival_time)
                    if pcb.response_time is None:
                        issues.append(f"Process {pcb.process_id}: No response time")
                    elif abs(pcb.response_time - expected_response) > 0.01:
                        issues.append(f"Process {pcb.process_id}: Response time mismatch. "
                                    f"Expected {expected_response:.2f}, got {pcb.response_time:.2f}")
                    
                    # Turnaround time validation
                    expected_turnaround = pcb.finish_time - pcb.arrival_time
                    if abs(pcb.turnaround_time - expected_turnaround) > 0.01:
                        issues.append(f"Process {pcb.process_id}: Turnaround mismatch. "
                                    f"Expected {expected_turnaround:.2f}, got {pcb.turnaround_time:.2f}")
                    
                    # Waiting time validation
                    expected_waiting = expected_turnaround - pcb.burst_time
                    if abs(pcb.waiting_time - expected_waiting) > 0.01:
                        issues.append(f"Process {pcb.process_id}: Waiting time mismatch. "
                                    f"Expected {expected_waiting:.2f}, got {pcb.waiting_time:.2f}")
        
        return issues