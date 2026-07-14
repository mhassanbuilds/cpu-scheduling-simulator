import os

# Directory paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), 'Data')
RESULTS_DIR = os.path.join(os.path.dirname(BASE_DIR), 'results')

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

# File paths
PROCESS_INPUT_FILE = os.path.join(DATA_DIR, 'process_input.csv')
TRACE_LOG_FILE = os.path.join(DATA_DIR, 'trace_log.csv')
SUMMARY_METRICS_FILE = os.path.join(DATA_DIR, 'summary_metrics.csv')
GANTT_CHART_FILE = os.path.join(RESULTS_DIR, 'gantt_chart.png')
CPU_UTILIZATION_FILE = os.path.join(RESULTS_DIR, 'cpu_utilization_plot.png')
REPORT_FILE = os.path.join(RESULTS_DIR, 'report.txt')

# Scheduling parameters
DEFAULT_QUANTUM = 2  # Time quantum for Round Robin (in seconds)
SCHEDULING_ALGORITHMS = ['FCFS', 'RR', 'PRIORITY', 'SJF', 'MLQ']
DEFAULT_SCHEDULER_ALGO = 'RR'

# Process simulation parameters
MIN_BURST_TIME = 1
MAX_BURST_TIME = 10
MIN_PRIORITY = 1
MAX_PRIORITY = 50
PROCESS_EXECUTION_UNIT = 0.5  # Granularity of execution (seconds)
MAX_ARRIVAL_TIME = 20.0
DEFAULT_NUM_PROCESSES = 5

# Monitoring parameters
MONITOR_INTERVAL = 0.1  # How often to collect process stats (seconds)

# Process states
STATE_NEW = 'NEW'
STATE_READY = 'READY'
STATE_RUNNING = 'RUNNING'
STATE_WAITING = 'WAITING'
STATE_TERMINATED = 'TERMINATED'

# Logging configuration
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_LEVEL = 'INFO'

# # Visualization settings
# GANTT_CHART_HEIGHT = 6
# GANTT_CHART_WIDTH = 12
# DPI = 100



# Add to configuration.py after existing constants:

# GUI Configuration
GUI_UPDATE_INTERVAL = 0.1  # Seconds between GUI updates
SIMULATION_SPEEDS = [0.25, 0.5, 1.0, 2.0, 4.0]  # Available speed multipliers
DEFAULT_SIMULATION_SPEED = 1.0

# Visualization colors
PROCESS_COLORS = [
    '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7',
    '#DDA0DD', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9'
]

# Grid dimensions for RAM/CPU visualization
RAM_ROWS = 4
RAM_COLS = 3
CPU_SLOTS = 1  # Number of CPU execution slots

# Event types for GUI
EVENT_TYPES = {
    'PROCESS_CREATED': 'Process Created',
    'PROCESS_ADDED': 'Added to Queue',
    'DISPATCH': 'Dispatched to CPU',
    'SUSPEND': 'Suspended',
    'RESUME': 'Resumed',
    'TERMINATE': 'Terminated',
    'PREEMPT': 'Preempted',
    'QUEUE_UPDATE': 'Queue Updated',
    'SIMULATION_STARTED': 'Simulation Started',
    'SIMULATION_PAUSED': 'Simulation Paused',
    'SIMULATION_RESUMED': 'Simulation Resumed',
    'SIMULATION_STOPPED': 'Simulation Stopped'
}