import asyncio
import json
import random
import time
import math
import numpy as np
import websockets

async def simulate_robot():
    """
    Simulates a differential drive robot platform generating telemetry.
    Connects to the server over a WebSocket link and streams updates at 10Hz.
    """
    uri = "ws://localhost:8000/ws/robot"
    
    # Physical states
    battery = 100.0
    x, y, theta = 0.0, 0.0, 0.0
    t = 0.0
    
    # Failure/warning simulation constants
    possible_errors = [
        "LIDAR_SENSOR_OCCLUSION",
        "MOTOR_OVERCURRENT_WARNING",
        "IMU_DRIFT_DETECTED",
        "BUMPER_COLLISION_WARNING",
        "CAMERA_FRAME_DROP"
    ]
    
    # Active structural errors list
    active_errors = []
    error_timer = 0.0
    
    print(f"Connecting to telemetry server at {uri}...")
    while True:
        try:
            async with websockets.connect(uri) as websocket:
                print("Successfully established link with telemetry server.")
                
                while True:
                    t += 0.1  # dt = 100ms
                    
                    # 1. Simulate differential drive movement with continuous turning
                    base_velocity = 1.0 + 0.3 * math.sin(t * 0.05)
                    steer = 0.4 * math.cos(t * 0.1)
                    
                    # Add sensory noise to motor velocities using NumPy
                    left_vel = base_velocity - steer + np.random.normal(0, 0.03)
                    right_vel = base_velocity + steer + np.random.normal(0, 0.03)
                    
                    # Kinematics integration
                    v = (left_vel + right_vel) / 2.0
                    omega = (right_vel - left_vel) / 0.6  # Wheelbase width = 0.6m
                    theta += omega * 0.1  # Update heading angle
                    x += v * math.cos(theta) * 0.1
                    y += v * math.sin(theta) * 0.1
                    
                    # Coordinate deviation (error from target path)
                    # Simulated path: a sine curve running along the X-axis
                    target_y = 2.0 * math.sin(x * 0.5)
                    coord_error = abs(y - target_y)
                    
                    # 2. Simulate battery drain patterns
                    # Drain rate is higher when motors run faster
                    drain_rate = 0.005 * (1.0 + abs(left_vel) + abs(right_vel))
                    battery -= drain_rate
                    
                    # Handle battery recharge event if empty
                    if battery <= 5.0:
                        battery = 100.0
                        active_errors.append("BATTERY_RECHARGE_CYCLE_TRIGGERED")
                        error_timer = t + 3.0  # Clear message in 3 seconds
                    
                    # 3. Model confidence coefficients
                    # Model confidence drops when error or velocity is high, simulating ML uncertainty
                    model_confidence = 0.99 - (0.02 * coord_error) - (0.01 * abs(omega)) - abs(np.random.normal(0, 0.005))
                    model_confidence = max(0.4, min(1.0, model_confidence))
                    
                    # 4. Randomized failure events (structural errors)
                    # Check if we should clear existing error messages
                    if active_errors and t > error_timer:
                        active_errors = []
                    
                    # 1% chance of a new error occurring if none are active
                    if not active_errors and random.random() < 0.01:
                        active_errors.append(random.choice(possible_errors))
                        error_timer = t + 5.0  # Persist error for 5 seconds
                    
                    # Explicit battery warnings
                    if battery < 20.0 and "LOW_BATTERY_WARNING" not in active_errors:
                        active_errors.append("LOW_BATTERY_WARNING")
                    
                    # Packetize telemetry payload
                    telemetry = {
                        "timestamp": round(time.time(), 3),
                        "status": "OPERATIONAL" if not active_errors else ("ERROR" if any("COLLISION" in err or "RECHARGE" in err for err in active_errors) else "WARNING"),
                        "battery": round(battery, 2),
                        "position": {
                            "x": round(x, 3),
                            "y": round(y, 3),
                            "theta": round(theta, 3)
                        },
                        "velocities": {
                            "left": round(left_vel, 3),
                            "right": round(right_vel, 3)
                        },
                        "errors": active_errors,
                        "model_confidence": round(model_confidence, 4),
                        "coordinate_error": round(coord_error, 4)
                    }
                    
                    # Send payload
                    await websocket.send(json.dumps(telemetry))
                    
                    # 10Hz updates
                    await asyncio.sleep(0.1)
                    
        except (websockets.exceptions.ConnectionClosedError, ConnectionRefusedError, OSError) as e:
            print(f"Telemetry server link down ({e}). Retrying connection in 3 seconds...")
            await asyncio.sleep(3)

if __name__ == "__main__":
    try:
        asyncio.run(simulate_robot())
    except KeyboardInterrupt:
        print("\nRobot simulation agent shutdown successfully.")
