<p align="center">
  <img src="assets/banner.png" width="100%" alt="CPU Scheduling Simulator Banner">
</p>

<h1 align="center">Interactive CPU Scheduling Simulator</h1>

<h3 align="center">
Visualizing CPU Scheduling Algorithms Through an Interactive Desktop Application
</h3>

<p align="center">
An interactive desktop application built with <strong>Python</strong> and <strong>Tkinter</strong> that simulates and visualizes classical CPU scheduling algorithms using real-time process execution, Gantt chart visualization, performance analytics, and process state monitoring.
</p>

<p align="center">

<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white"/>

<img src="https://img.shields.io/badge/Tkinter-FFB000?style=for-the-badge"/>

<img src="https://img.shields.io/badge/Matplotlib-11557C?style=for-the-badge&logo=plotly&logoColor=white"/>

<img src="https://img.shields.io/badge/ReportLab-EA4335?style=for-the-badge"/>

<img src="https://img.shields.io/badge/Psutil-009688?style=for-the-badge"/>

</p>

<p align="center">

<img src="https://img.shields.io/badge/Desktop_Application-Windows-0078D6?style=for-the-badge"/>

<img src="https://img.shields.io/badge/GUI-Tkinter-00599C?style=for-the-badge"/>

</p>

---

# Overview

CPU Scheduling is one of the most fundamental concepts in Operating Systems, yet understanding how different scheduling algorithms execute processes can be challenging without visualization.

This project provides an interactive CPU Scheduling Simulator that demonstrates how multiple scheduling algorithms manage processes in real time. Users can choose different algorithms, configure simulation parameters, observe process execution, monitor CPU utilization, compare scheduling performance, and visualize execution timelines through an intuitive graphical interface.

The simulator combines scheduling logic with rich GUI visualization to create an educational tool suitable for students, educators, and anyone interested in learning Operating System scheduling concepts.

---

# Features

- Interactive Tkinter Desktop GUI
- Real-Time Process Simulation
- Live CPU & Ready Queue Visualization
- Interactive Gantt Chart
- Event Logging System
- Process Monitoring Table
- CPU Utilization Graph
- Throughput Visualization
- Algorithm Performance Comparison
- Simulation Statistics Dashboard
- Export Gantt Chart as Image/PDF
- Save Event Logs
- Real OS Process Integration using Psutil

---

# Supported Scheduling Algorithms

- First Come First Serve (FCFS)
- Shortest Job First (SJF)
- Priority Scheduling
- Round Robin (RR)
- Multi-Level Queue (MLQ)

---

# Technology Stack

| Category | Technologies |
|-----------|--------------|
| Programming Language | Python |
| GUI Framework | Tkinter |
| Visualization | Matplotlib |
| System Monitoring | Psutil |
| Report Generation | ReportLab |
| Data Handling | JSON |
| Concurrency | Threading |
| Architecture | Object-Oriented Programming (OOP) |

---

# Project Architecture

<p align="center">
<img src="assets/project-architecture.png" width="100%" alt="Project Architecture">
</p>

The application follows a modular architecture where the dashboard interacts with the dispatcher, which coordinates the CPU Scheduler and Process Control Blocks (PCB). The scheduling engine communicates with multiple visualization components to display process execution, scheduling timelines, system statistics, and simulation results in real time.

---

# Getting Started

## Clone the Repository

```bash
git clone https://github.com/mhassanbuilds/cpu-scheduling-simulator.git
```

```bash
cd cpu-scheduling-simulator
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Run the Application

```bash
python main.py
```

---

# Project Structure

```text
cpu-scheduling-simulator/
│
├── assets/
│   ├── banner.png
│   └── project-architecture.png
│
├── screenshots/
│   ├── 01-dashboard-overview.png
│   ├── 02-process-visualization.png
│   ├── 03-gantt-chart.png
│   ├── 04-process-table.png
│   ├── 05-event-log.png
│   ├── 06-statistics.png
│   └── 07-simulation-complete.png
│
├── Modules/
│   ├── __init__.py
│   ├── dashboard.py
│   ├── dispatcher.py
│   ├── scheduler.py
│   ├── PCB.py
│   ├── process_maker.py
│   ├── gui_process_simulation.py
│   ├── gui_process_table.py
│   ├── gui_gantt_chart.py
│   ├── gui_performance_graph.py
│   ├── gui_event_log.py
│   ├── gui_vertical_panel.py
│   └── configuration.py
│
├── main.py
├── requirements.txt
├── LICENSE
└── README.md
```

---

# Author

**Muhammad Hassan**

<p>

<a href="https://github.com/mhassanbuilds">
<img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white"/>
</a>

<a href="https://linkedin.com/in/muhammad-hassan753">
<img src="https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white"/>
</a>

<a href="mailto:sadiqhassan753@gmail.com">
<img src="https://img.shields.io/badge/Email-EA4335?style=for-the-badge&logo=gmail&logoColor=white"/>
</a>

</p>

---

# License

This project is licensed under the **MIT License**.

See the **LICENSE** file for complete license details.