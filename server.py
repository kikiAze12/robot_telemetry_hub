import logging
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("TelemetryServer")

app = FastAPI(
    title="Robot Telemetry Hub",
    description="Enterprise middleware for autonomous robot fleet telemetry ingestion and broadcasting."
)

# Setup templates directory
templates = Jinja2Templates(directory="templates")

# Keep track of active web dashboard clients
class ConnectionManager:
    def __init__(self):
        self.active_connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"Client connected. Active clients: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"Client disconnected. Active clients: {len(self.active_connections)}")

    async def broadcast(self, message: str):
        if not self.active_connections:
            return
        
        # Capture disconnected sockets to prune them
        disconnected_sockets = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.warning(f"Failed to send to client, marking for cleanup: {e}")
                disconnected_sockets.append(connection)
        
        for connection in disconnected_sockets:
            self.disconnect(connection)

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def get_dashboard(request: Request):
    """
    Renders the mission control telemetry dashboard.
    """
    return templates.TemplateResponse(request=request, name="index.html")

@app.websocket("/ws/client")
async def client_websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for web dashboards to subscribe to live telemetry.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection open and listen for any client messages (or ping/pong)
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket client error: {e}")
        manager.disconnect(websocket)

@app.websocket("/ws/robot")
async def robot_websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for robot simulation agents to publish telemetry.
    """
    await websocket.accept()
    logger.info("Autonomous Robot Agent simulation connected to telemetry pipeline.")
    try:
        while True:
            # Ingest raw text telemetry from the robot
            data = await websocket.receive_text()
            
            # Validate JSON structure
            try:
                payload = json.loads(data)
                # Attach server ingestion timestamp metadata if needed
                # Broadcast immediately to all active dashboard clients
                await manager.broadcast(json.dumps(payload))
            except json.JSONDecodeError:
                logger.error("Received malformed non-JSON telemetry packet from robot.")
            except Exception as e:
                logger.error(f"Error processing telemetry packet: {e}")
                
    except WebSocketDisconnect:
        logger.info("Autonomous Robot Agent simulation disconnected.")
    except Exception as e:
        logger.error(f"WebSocket robot link error: {e}")
