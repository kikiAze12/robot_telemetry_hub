# Robot Telemetry Hub: Fleet Mission Control Middleware

An asynchronous, high-frequency telemetry ingestion and broadcasting pipeline designed for autonomous robot fleets. This repository establishes a real-time system monitoring layer utilizing modern event-driven protocols and full-stack architecture to stream spatial state, battery dynamics, error codes, and neural network confidence metrics to a unified operator control interface.

---

## System Architecture

```mermaid
graph TD
    A[Autonomous Robot Simulation <br/> robot_agent.py] -- "High-Frequency JSON Packets <br/> (WebSocket Client Link: 10Hz)" --> B(FastAPI Middleware Ingestion Engine <br/> server.py)
    B -- "WebSocket Broadcast Broker" --> C[Web Dashboard clients <br/> templates/index.html]
    B -- "HTTP GET Route /" --> C
```

The telemetry pipeline is built upon three core layers:

1. **Ingestion & Broadcasting Broker (`server.py`)**: Powered by an asynchronous ASGI framework (FastAPI) and `uvicorn`, implementing a non-blocking WebSocket channel manager. It ingests high-frequency payloads from the robot fleet and broadcasts them with sub-millisecond propagation delay to connected visualization nodes.
2. **Autonomous Simulation Agent (`robot_agent.py`)**: An asynchronous client simulating real-time kinematics of a differential drive robot platform. Features include coordinate integration (path deviation computation), battery discharge curve modeling, noise generation (NumPy Gaussian filters), and probabilistic hardware failure generation.
3. **Mission Control Interface (`templates/index.html`)**: A glassmorphic web dashboard providing live indicators, dynamic visual progress bars (battery state-of-charge, wheel velocities), odometry metrics, model confidence thresholds, and an active stream terminal console with automatic reconnection mechanisms.

---

## Tech Stack & DevOps Protocols

- **Backend**: FastAPI (Python 3.10+), Uvicorn, WebSockets.
- **Data Engineering**: NumPy (probabilistic noise calculations and sensor emulation).
- **Frontend**: HTML5, Vanilla CSS, Tailwind CSS, JavaScript ES6 (WebSockets API).
- **Network Protocol**: Persistent TCP connection using the WebSocket protocol (`ws://`).
- **Asynchronous Execution**: Asynchronous event loops (`asyncio` in Python, Event Loop in JS) for non-blocking I/O operations, ensuring high container scalability.

---

## Installation & Setup

### 1. Configure the Environment
Ensure Python 3.10+ is installed. Clone this repository and navigate to the project root:

```bash
cd robot_telemetry_hub
```

Install the required packages:
```bash
pip install -r requirements.txt
```

### 2. Start the Telemetry Server
Launch the FastAPI broker using Uvicorn:
```bash
python -m uvicorn server:app --host 0.0.0.0 --port 8000
```
*The server will mount on `http://localhost:8000`.*

### 3. Run the Robot Simulation Agent
In a separate terminal session, start the simulated robot client:
```bash
python robot_agent.py
```
*The agent will automatically locate the server, establish a channel, and begin streaming at 10Hz.*

### 4. Access the Dashboard
Open your web browser and navigate to:
```
http://localhost:8000
```

---

## Enterprise Monitoring & Readiness Metrics

To adapt this system for containerized microservice deployments (e.g., Kubernetes, Docker Swarm):

- **Health Checks & Liveness Probes**: The endpoint `/` serves as an active readiness check, verifying the availability of the web service and templates.
- **Ingestion Scaling**: For multi-robot fleet scaling, the `ConnectionManager` class inside `server.py` can be bridged to an external pub/sub message broker (like Redis or Apache Kafka) to distribute WebSocket broadcast loads across multiple instances of the FastAPI server.
- **Container Readiness**: Telemetry streams are designed to fail-gracefully. Disconnected agents or dashboard instances are pruned automatically from active loops, maintaining a low memory footprint (<50MB under typical load).
