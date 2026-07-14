"""
process_maker.py - Process Generator with Real OS Process Integration
Fixed version with proper pickling support
"""

import multiprocessing
import random
import time
import os
import sys
import signal
from .PCB import PCB
from configuration import (
    MIN_BURST_TIME, MAX_BURST_TIME, 
    MIN_PRIORITY, MAX_PRIORITY,
    MAX_ARRIVAL_TIME
)


def real_process_worker(process_id, arrival_time, burst_time, control_pipe):
    """
    Worker function for real OS processes
    Uses a control pipe instead of Event for better compatibility
    """
    pid = os.getpid()
    
    try:
        # Signal process started
        control_pipe.send(('STARTED', pid, process_id))
        
        # Wait until arrival time
        time.sleep(arrival_time)
        
        # Signal arrival
        control_pipe.send(('ARRIVED', time.time(), process_id))
        
        # Main execution loop
        start_time = time.time()
        remaining_time = burst_time
        
        while remaining_time > 0:
            # Check for control messages
            if control_pipe.poll():
                message = control_pipe.recv()
                if message == 'PAUSE':
                    # Pause until resume message
                    while True:
                        if control_pipe.poll():
                            msg = control_pipe.recv()
                            if msg == 'RESUME':
                                break
                        time.sleep(0.01)
                elif message == 'TERMINATE':
                    control_pipe.send(('TERMINATED', time.time(), process_id))
                    return
                elif message == 'CHECK_STATUS':
                    control_pipe.send(('STATUS', remaining_time, process_id))
            
            # Simulate CPU work
            _ = sum(i * i for i in range(1000))
            
            # Update time
            elapsed = time.time() - start_time
            remaining_time = burst_time - elapsed
            
            if remaining_time <= 0:
                break
                
            # Small sleep to prevent CPU hogging
            time.sleep(0.01)
        
        # Signal completion
        control_pipe.send(('COMPLETED', time.time(), process_id))
        
    except Exception as e:
        control_pipe.send(('ERROR', str(e), process_id))
    finally:
        control_pipe.close()


class RealProcessManager:
    """
    Manages real OS processes for simulation
    Fixed version with proper pickling support
    """
    
    def __init__(self):
        self.processes = {}  # process_id -> {'proc': Process, 'parent_conn': Connection, 'state': str}
        self.simulation_speed = 1.0
        
    def create_real_process(self, pcb, simulation_speed=1.0):
        """
        Create a real OS process for a PCB
        Uses pipes for communication instead of Events
        """
        # Create pipe for communication
        parent_conn, child_conn = multiprocessing.Pipe()
        
        # Calculate actual execution time considering simulation speed
        actual_burst_time = pcb.burst_time / simulation_speed
        
        # Create real OS process
        process = multiprocessing.Process(
            target=real_process_worker,
            args=(
                pcb.process_id,
                pcb.arrival_time / simulation_speed,
                actual_burst_time,
                child_conn
            ),
            name=f"Process-{pcb.process_id}",
            daemon=True  # Auto-terminate when main process exits
        )
        
        # Start the process
        process.start()
        
        # Close child connection in parent
        child_conn.close()
        
        # Wait for process to signal start
        try:
            message, data1, data2 = parent_conn.recv()
            if message == 'STARTED':
                pcb.pid = data1  # OS PID
                pcb.os_pid = data1
        except EOFError:
            # Process terminated before sending start
            return None
        
        # Store process info
        process_info = {
            'proc': process,
            'parent_conn': parent_conn,
            'state': 'READY',
            'start_time': None,
            'pcb': pcb,
            'burst_time': actual_burst_time
        }
        
        self.processes[pcb.process_id] = process_info
        self.simulation_speed = simulation_speed
        
        return process_info
    
    def pause_process(self, process_id):
        """Pause a real OS process"""
        if process_id in self.processes:
            process_info = self.processes[process_id]
            try:
                process_info['parent_conn'].send('PAUSE')
                process_info['state'] = 'PAUSED'
                return True
            except:
                return False
        return False
    
    def resume_process(self, process_id):
        """Resume a paused real OS process"""
        if process_id in self.processes:
            process_info = self.processes[process_id]
            try:
                process_info['parent_conn'].send('RESUME')
                process_info['state'] = 'RUNNING'
                return True
            except:
                return False
        return False
    
    def terminate_process(self, process_id):
        """Terminate a real OS process"""
        if process_id in self.processes:
            process_info = self.processes[process_id]
            
            try:
                # Send terminate signal
                process_info['parent_conn'].send('TERMINATE')
                
                # Wait for termination confirmation
                try:
                    message, _, _ = process_info['parent_conn'].recv(timeout=1.0)
                    if message == 'TERMINATED':
                        process_info['parent_conn'].close()
                except:
                    pass
                
                # Force terminate if still alive
                if process_info['proc'].is_alive():
                    process_info['proc'].terminate()
                    process_info['proc'].join(timeout=1.0)
                
                # Force kill if still alive
                if process_info['proc'].is_alive():
                    os.kill(process_info['proc'].pid, signal.SIGKILL)
                
                process_info['state'] = 'TERMINATED'
                del self.processes[process_id]
                return True
            except Exception as e:
                print(f"Error terminating process {process_id}: {e}")
                return False
        return False
    
    def get_process_status(self, process_id):
        """Get status of a real OS process"""
        if process_id in self.processes:
            process_info = self.processes[process_id]
            
            # Try to get current status
            try:
                if process_info['parent_conn'].poll():
                    message, data1, data2 = process_info['parent_conn'].recv()
                    if message == 'COMPLETED':
                        process_info['state'] = 'COMPLETED'
                    elif message == 'ERROR':
                        process_info['state'] = 'ERROR'
                        process_info['error'] = data1
            except:
                pass
            
            return {
                'process_id': process_id,
                'os_pid': process_info['proc'].pid,
                'state': process_info['state'],
                'is_alive': process_info['proc'].is_alive(),
                'exitcode': process_info['proc'].exitcode,
                'pcb_state': process_info['pcb'].state if process_info['pcb'] else None
            }
        return None
    
    def check_process_updates(self):
        """Check for updates from all processes"""
        updates = []
        for process_id, process_info in list(self.processes.items()):
            try:
                if process_info['parent_conn'].poll():
                    message, data1, data2 = process_info['parent_conn'].recv()
                    updates.append({
                        'process_id': process_id,
                        'message': message,
                        'data1': data1,
                        'data2': data2
                    })
                    
                    if message == 'COMPLETED':
                        process_info['state'] = 'COMPLETED'
                    elif message == 'TERMINATED':
                        process_info['state'] = 'TERMINATED'
                    elif message == 'ERROR':
                        process_info['state'] = 'ERROR'
            except:
                pass
        
        return updates
    
    def cleanup_all_processes(self):
        """Clean up all real OS processes"""
        for process_id in list(self.processes.keys()):
            self.terminate_process(process_id)
        self.processes.clear()


class ProcessGenerator:
    """
    Generates PCBs with optional real OS process creation
    Fixed version for better compatibility
    """
    
    def __init__(self, algorithm='FCFS', time_scale=1.0):
        self.algorithm = algorithm
        self.time_scale = time_scale
        self.pcb_list = []
        self.process_counter = 0
        
        # Real process manager (created only if needed)
        self.real_process_manager = None
        
        # Process generation parameters
        self.default_burst_range = (MIN_BURST_TIME, MAX_BURST_TIME)
        self.default_priority_range = (MIN_PRIORITY, MAX_PRIORITY)
        self.default_arrival_range = (0, MAX_ARRIVAL_TIME)
    
    def create_processes(self, num_processes, create_real_processes=False, **kwargs):
        """
        Create processes with optional real OS process instantiation
        
        Args:
            num_processes: Number of processes to create
            create_real_processes: Whether to create real OS processes
            **kwargs: Custom parameters
        
        Returns:
            List of PCB objects
        """
        self.pcb_list = []
        self.process_counter = 0
        
        # Initialize real process manager if needed
        if create_real_processes and self.real_process_manager is None:
            self.real_process_manager = RealProcessManager()
        
        # Get custom parameters or use defaults
        burst_range = kwargs.get('burst_range', self.default_burst_range)
        priority_range = kwargs.get('priority_range', self.default_priority_range)
        arrival_range = kwargs.get('arrival_range', self.default_arrival_range)
        custom_names = kwargs.get('custom_names', None)
        
        # Create processes
        for i in range(num_processes):
            if custom_names and i < len(custom_names):
                process_id = custom_names[i]
            else:
                process_id = f"P{i+1}"
            
            # Generate random attributes
            burst_time = random.randint(*burst_range)
            priority = random.randint(*priority_range)
            arrival_time = random.uniform(*arrival_range)
            
            # Create PCB
            pcb = self._create_pcb(
                process_id=process_id,
                arrival_time=arrival_time,
                burst_time=burst_time,
                priority=priority
            )
            
            # Create real OS process if requested
            if create_real_processes and self.real_process_manager:
                success = self.real_process_manager.create_real_process(pcb, self.time_scale)
                if success:
                    pcb.real_process = True
                else:
                    pcb.real_process = False
            else:
                pcb.real_process = False
            
            self.pcb_list.append(pcb)
            self.process_counter += 1
        
        # Sort by arrival time for FCFS algorithms
        if self.algorithm in ['FCFS', 'RR', 'SJF']:
            self.pcb_list.sort(key=lambda x: x.arrival_time)
        
        return self.pcb_list
    
    def _create_pcb(self, process_id, arrival_time, burst_time, priority):
        """Create a PCB with given parameters"""
        pcb = PCB(
            process_id=process_id,
            arrival_time=arrival_time,
            burst_time=burst_time,
            priority=priority
        )
        
        # Set initial state
        pcb.update_state(PCB.STATE_NEW)
        
        # Add creation timestamp
        pcb.creation_time = time.time()
        
        return pcb
    
    def pause_all_processes(self):
        """Pause all real OS processes"""
        if self.real_process_manager:
            for process_id in self.real_process_manager.processes.keys():
                self.real_process_manager.pause_process(process_id)
    
    def resume_all_processes(self):
        """Resume all real OS processes"""
        if self.real_process_manager:
            for process_id in self.real_process_manager.processes.keys():
                self.real_process_manager.resume_process(process_id)
    
    def terminate_all_processes(self):
        """Terminate all real OS processes"""
        if self.real_process_manager:
            self.real_process_manager.cleanup_all_processes()
    
    def control_process(self, process_id, action):
        """
        Control a specific real OS process
        
        Args:
            process_id: Process identifier
            action: 'PAUSE', 'RESUME', or 'TERMINATE'
        
        Returns:
            Success status
        """
        if not self.real_process_manager:
            return False
        
        if action == 'PAUSE':
            return self.real_process_manager.pause_process(process_id)
        elif action == 'RESUME':
            return self.real_process_manager.resume_process(process_id)
        elif action == 'TERMINATE':
            return self.real_process_manager.terminate_process(process_id)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    def get_process_status_all(self):
        """Get status of all real OS processes"""
        if not self.real_process_manager:
            return []
        
        # Check for updates
        self.real_process_manager.check_process_updates()
        
        status_list = []
        for process_id in self.real_process_manager.processes.keys():
            status = self.real_process_manager.get_process_status(process_id)
            if status:
                status_list.append(status)
        
        return status_list
    
    def update_pcb_from_real_process(self, pcb):
        """
        Update PCB state based on real OS process status
        
        Args:
            pcb: PCB to update
        
        Returns:
            Updated PCB
        """
        if not self.real_process_manager or not pcb.real_process:
            return pcb
        
        status = self.real_process_manager.get_process_status(pcb.process_id)
        if status:
            if status['state'] == 'COMPLETED':
                pcb.update_state(PCB.STATE_TERMINATED)
                pcb.finish_time = time.time()
            elif status['state'] == 'RUNNING':
                pcb.update_state(PCB.STATE_RUNNING)
            elif status['state'] == 'PAUSED':
                pcb.update_state(PCB.STATE_READY)
            elif status['state'] == 'ERROR':
                pcb.update_state(PCB.STATE_TERMINATED)
        
        return pcb
    
    def get_process_table_data(self):
        """Get process data formatted for GUI table display"""
        table_data = []
        for pcb in self.pcb_list:
            # Update PCB state from real process if applicable
            if pcb.real_process:
                self.update_pcb_from_real_process(pcb)
            
            table_data.append({
                'Process ID': pcb.process_id,
                'PID': pcb.pid,
                'Arrival Time': f"{pcb.arrival_time:.2f}",
                'Burst Time': f"{pcb.burst_time:.2f}",
                'Remaining Time': f"{pcb.remaining_time:.2f}",
                'Priority': pcb.priority,
                'State': pcb.state,
                'Queue Level': pcb.queue_level,
                'Real Process': 'Yes' if pcb.real_process else 'No',
                'Color': pcb.color
            })
        
        return table_data
    
    def reset(self):
        """Reset the process generator"""
        self.terminate_all_processes()
        self.real_process_manager = None
        self.pcb_list = []
        self.process_counter = 0


def pcb_factory(process_id, burst_range=(1, 10), priority_range=(1, 5), 
                arrival_range=(0, 5), create_real_process=False):
    """
    Factory function to create a PCB with optional real OS process
    
    Args:
        process_id: Process identifier
        burst_range: Range for random burst time
        priority_range: Range for random priority
        arrival_range: Range for random arrival time
        create_real_process: Whether to create real OS process
    
    Returns:
        PCB object
    """
    burst_time = random.randint(*burst_range)
    priority = random.randint(*priority_range)
    arrival_time = random.uniform(*arrival_range)
    
    pcb = PCB(
        process_id=process_id,
        arrival_time=arrival_time,
        burst_time=burst_time,
        priority=priority
    )
    
    # Create real process if requested
    if create_real_process:
        manager = RealProcessManager()
        manager.create_real_process(pcb)
        pcb.real_process = True
    
    return pcb


# Simple CLI for testing real processes
if __name__ == "__main__":
    print("=== Testing Real Process Generation ===\n")
    
    # Create generator
    generator = ProcessGenerator(algorithm='FCFS', time_scale=1.0)
    
    try:
        # Create 2 real processes
        print("Creating 2 real OS processes...")
        processes = generator.create_processes(2, create_real_processes=True)
        
        print("\nProcesses created:")
        for pcb in processes:
            print(f"  {pcb.process_id}: PID={pcb.pid}, Real={pcb.real_process}")
        
        # Let processes start
        time.sleep(0.5)
        
        # Check status
        print("\nProcess status:")
        status_list = generator.get_process_status_all()
        for status in status_list:
            print(f"  {status['process_id']}: {status['state']}")
        
        # Resume a process
        print("\nResuming process P1...")
        generator.control_process('P1', 'RESUME')
        time.sleep(1)
        
        # Check status again
        print("\nUpdated status:")
        status_list = generator.get_process_status_all()
        for status in status_list:
            print(f"  {status['process_id']}: {status['state']}")
        
        # Pause the process
        print("\nPausing process P1...")
        generator.control_process('P1', 'PAUSE')
        time.sleep(0.5)
        
        # Terminate all
        print("\nTerminating all processes...")
        generator.terminate_all_processes()
        
        print("\nTest completed successfully!")
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        generator.terminate_all_processes()