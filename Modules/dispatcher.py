import time
import threading


class Dispatcher:
    
    def __init__(self, scheduler, logger=None):
        self.scheduler = scheduler
        self.logger = logger
        
        # Execution control
        self.is_running = False
        self.is_paused = False
        self.simulation_speed = 1.0  # 1x real-time
        self.simulation_thread = None
        
        # Process tracking
        self.active_processes = {}  # process_id -> PCB
        self.execution_timeline = []
        
        # GUI callbacks
        self.state_update_callback = None
        self.visual_update_callback = None
        self.metrics_update_callback = None
    
    def set_callbacks(self, state_callback=None, visual_callback=None, metrics_callback=None):
        """Set GUI callbacks"""
        self.state_update_callback = state_callback
        self.visual_update_callback = visual_callback
        self.metrics_update_callback = metrics_callback
        
    def dispatch(self, pcb, force=False):

        if not pcb or pcb.is_completed():
            return False
        
        # Ensure process has arrived
        if pcb.arrival_time > self.scheduler.current_time:
            return False
        
        # Suspend current process if needed
        if self.scheduler.current_process and not force:
            self.suspend(self.scheduler.current_process)
        
        # CRITICAL FIX: Set start time BEFORE updating state
        if pcb.start_time is None:
            pcb.start_time = self.scheduler.current_time
        
        # Update PCB metadata with SIMULATION TIME
        pcb.update_state(pcb.STATE_RUNNING, self.scheduler.current_time)
        
        # Calculate response time (use simulation time)
        if pcb.response_time is None:
            pcb.response_time = max(0, self.scheduler.current_time - pcb.arrival_time)
        
        # Set as current process
        self.scheduler.current_process = pcb
        self.scheduler.quantum_used = 0
        self.scheduler.last_dispatch_time = self.scheduler.current_time  # FIXED
        self.active_processes[pcb.process_id] = pcb
        
        # Update GUI
        self._update_gui_state('DISPATCH', pcb)
        
        # Log dispatch
        if self.logger:
            self.logger.log_dispatch(pcb, self.scheduler.current_time)
        
        return True
    
    def suspend(self, pcb):
        """
        Suspend a running process (for preemption)
        
        Args:
            pcb: Process Control Block to suspend
        """
        if not pcb or not pcb.is_running():
            return
        
        # Save current execution state
        pcb.update_state(pcb.STATE_READY)
        pcb.context_switches += 1
        
        # Update GUI
        self._update_gui_state('SUSPEND', pcb)
        
        # Remove from active processes
        if pcb.process_id in self.active_processes:
            del self.active_processes[pcb.process_id]
        
        if self.logger:
            self.logger.log_suspend(pcb, self.scheduler.current_time)
    
    def resume(self, pcb):
 
        if not pcb or pcb.is_running() or pcb.is_completed():
            return
        
        # Update state
        pcb.update_state(pcb.STATE_RUNNING)
        
        # Update GUI
        self._update_gui_state('RESUME', pcb)
        
        if self.logger:
            self.logger.log_resume(pcb, self.scheduler.current_time)
    
    def terminate(self, pcb, normal=True):
        """
        Terminate a process with proper timing
        """
        if not pcb or pcb.is_completed():
            return
        
        # Only set finish time if not already set
        if pcb.finish_time is None:
            pcb.finish_time = self.scheduler.current_time
        
        # CRITICAL: Calculate turnaround time before updating state
        if pcb.finish_time is not None and pcb.arrival_time is not None:
            pcb.turnaround_time = max(0, pcb.finish_time - pcb.arrival_time)
            
            # Calculate waiting time (turnaround - burst_time)
            # Use original burst_time, not execution_time
            if pcb.burst_time is not None:
                pcb.waiting_time = max(0, pcb.turnaround_time - pcb.burst_time)
        
        # Update PCB state
        pcb.update_state(pcb.STATE_TERMINATED, pcb.finish_time)
        
        # Ensure response time is set
        if pcb.response_time is None and pcb.start_time is not None:
            pcb.response_time = max(0, pcb.start_time - pcb.arrival_time)
        
        # Remove from active processes
        if pcb.process_id in self.active_processes:
            del self.active_processes[pcb.process_id]
        
        # Update GUI
        self._update_gui_state('TERMINATE', pcb)
        
        # Update metrics with calculated values
        if self.metrics_update_callback:
            self.metrics_update_callback({
                'process_id': pcb.process_id,
                'finish_time': pcb.finish_time,
                'turnaround_time': pcb.turnaround_time,
                'waiting_time': pcb.waiting_time,
                'response_time': pcb.response_time,
                'burst_time': pcb.burst_time,
                'execution_time': pcb.execution_time
            })
        
        if self.logger:
            self.logger.log_terminate(pcb, self.scheduler.current_time, normal)
            
    def update_pcb_metadata(self, pcb, execution_time):
        """
        Update PCB metadata after execution
        
        Args:
            pcb: Process Control Block
            execution_time: Time executed in this quantum
        """
        if not pcb:
            return
        
        # Update remaining time with simulation time
        remaining = pcb.update_remaining_time(execution_time, self.scheduler.current_time)
        
        # Update GUI with progress
        if self.visual_update_callback:
            progress_data = {
                'process_id': pcb.process_id,
                'remaining_time': remaining,
                'progress_percentage': pcb.get_progress_percentage(),
                'execution_time': execution_time
            }
            self.visual_update_callback(progress_data)
    
    # ------------------- Simulation Control -------------------
    
    def start_simulation(self, time_step=0.1):
        """Start the simulation in a separate thread"""
        if self.is_running:
            return
        
        self.is_running = True
        self.is_paused = False
        
        self.simulation_thread = threading.Thread(
            target=self._simulation_loop,
            args=(time_step,),
            daemon=True
        )
        self.simulation_thread.start()
        
        if self.state_update_callback:
            self.state_update_callback('SIMULATION_STARTED', None)
    
    def pause_simulation(self):
        """Pause the simulation"""
        self.is_paused = True
        
        if self.state_update_callback:
            self.state_update_callback('SIMULATION_PAUSED', None)
    
    def resume_simulation(self):
        """Resume the simulation"""
        self.is_paused = False
        
        if self.state_update_callback:
            self.state_update_callback('SIMULATION_RESUMED', None)
    
    def stop_simulation(self):
        """Stop the simulation"""
        self.is_running = False
        
        if self.simulation_thread:
            self.simulation_thread.join(timeout=1.0)
        
        # Terminate all active processes
        for pcb in list(self.active_processes.values()):
            self.terminate(pcb, normal=False)
        
        if self.state_update_callback:
            self.state_update_callback('SIMULATION_STOPPED', None)
    
    def _simulation_loop(self, time_step):
        """Main simulation loop with proper quantum handling for RR"""
        last_real_time = time.time()
        
        while self.is_running:
            if self.is_paused:
                time.sleep(0.1)
                continue
            
            # Calculate real time elapsed
            current_real_time = time.time()
            real_elapsed = current_real_time - last_real_time
            
            # Apply simulation speed
            sim_elapsed = real_elapsed * self.simulation_speed
            
            # FIXED: Simplified quantum handling - let scheduler decide
            if sim_elapsed > 0:
                # Pass all elapsed time to scheduler
                # Scheduler will handle quantum limits internally
                self.scheduler.update_time(sim_elapsed)
            
            # Handle process selection if CPU is idle
            if self.scheduler.current_process is None:
                # Check for arrivals
                self.scheduler.handle_arrivals()
                next_pcb = self.scheduler.get_next_process()
                if next_pcb:
                    self.dispatch(next_pcb)
            
            # Check for simulation completion
            if self.scheduler.is_simulation_complete():
                self.is_running = False
                if self.state_update_callback:
                    self.state_update_callback('SIMULATION_COMPLETED', None)
                break
            
            # Update last real time
            last_real_time = current_real_time
            
            # Control loop speed to prevent CPU hogging
            time.sleep(time_step)
    
    def get_execution_timeline(self):
        """Get execution timeline with proper simulation times"""
        timeline = []
        
        # Collect all execution periods from all processes
        for pcb in self.scheduler.processes:
            for start, end in pcb.execution_history:
                if end is not None:  # Only include completed periods
                    # Ensure times are simulation times, not real times
                    timeline.append({
                        'process': pcb.process_id,
                        'start': start,
                        'end': end,
                        'color': pcb.color,
                        'queue': getattr(pcb, 'queue_level', None)
                    })
        
        # Sort by start time
        return sorted(timeline, key=lambda x: x['start'])
    
    def set_simulation_speed(self, speed_multiplier):
        """Set simulation speed (1.0 = real-time)"""
        self.simulation_speed = max(0.1, min(speed_multiplier, 10.0))
    
    # ------------------- GUI Integration -------------------
    
    def _update_gui_state(self, event_type, pcb):
        """Update GUI with state changes"""
        if not self.state_update_callback:
            return
        
        state_data = {
            'event': event_type,
            'process': pcb.to_dict() if pcb else None,
            'timestamp': self.scheduler.current_time,
            'active_processes': len(self.active_processes),
            'cpu_busy': self.scheduler.current_process is not None
        }
        
        self.state_update_callback(event_type, state_data)
    
    def get_simulation_state(self):
        """Get current simulation state for GUI"""
        return {
            'is_running': self.is_running,
            'is_paused': self.is_paused,
            'speed': self.simulation_speed,
            'current_time': self.scheduler.current_time,
            'active_processes': [p.to_dict() for p in self.active_processes.values()],
            'current_process': self.scheduler.current_process.to_dict() 
                               if self.scheduler.current_process else None,
            'queue_snapshot': self.scheduler.get_queue_snapshots(),
            'statistics': self.scheduler.get_statistics()
        }
    
    def export_simulation_data(self):
        """Export simulation data for reports"""
        return {
            'configuration': {
                'algorithm': self.scheduler.algorithm,
                'quantum': self.scheduler.quantum,
                'num_queues': self.scheduler.num_queues,
                'simulation_speed': self.simulation_speed
            },
            'processes': [p.to_dict() for p in self.scheduler.processes],
            'statistics': self.scheduler.get_statistics(),
            'gantt_data': self.get_execution_timeline(),
            'events': self.scheduler.events,
            'completion_time': self.scheduler.current_time
        }
