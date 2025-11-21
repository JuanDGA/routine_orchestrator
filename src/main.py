#!/usr/bin/env python
import asyncio
import json
from typing import List
import rospy
from pydantic import BaseModel
from websockets.asyncio.client import connect
from navigation_msgs.srv import follow_routine as follow_routine_srv, follow_routineRequest
from navigation_msgs.msg import vector3, node


class Vector3(BaseModel):
    x: float
    y: float
    z: float


class Node(BaseModel):
    index: int
    text: str
    animation: str


class Routine(BaseModel):
    nodes: List[Node]
    line: List[Vector3]


class WebSocketClient:
    def __init__(self, ws_url: str):
        self.ws_url = ws_url
        self.follow_service = None
        
    def init_ros(self):
        """Initialize ROS node and service proxy"""
        rospy.init_node("routine_orchestator")
        rospy.wait_for_service("/routine_follower/follow")
        self.follow_service = rospy.ServiceProxy(
            "/routine_follower/follow", 
            follow_routine_srv
        )
    
    def process_routine(self, routine_data: dict):
        """Process the routine message with same logic as FastAPI version"""
        try:
            # Parse incoming data using Pydantic
            routine = Routine(**routine_data)
            
            # Build ROS service request
            req = follow_routineRequest()
            req.nodes = []
            req.line = []
            
            for nd in routine.nodes:
                n = node()
                n.text = str(nd.text)
                n.animation = str(nd.animation)
                req.nodes.append(n)
            
            for p in routine.line:
                v = vector3()
                v.x = p.x
                v.y = p.y
                v.z = p.z
                req.line.append(v)
            
            print(req)
            print(routine)
            
            # Call ROS service
            res = self.follow_service(req)
            return {"status": res.received}
            
        except Exception as e:
            print(f"Error processing routine: {e}")
            return {"status": False, "error": str(e)}
    
    async def listen(self):
        """Connect to websocket and listen for messages"""
        async with connect(self.ws_url) as websocket:
            print(f"Connected to WebSocket: {self.ws_url}")
            
            # Continuous listening loop
            async for message in websocket:
                print(f"Received message: {message}")
                
                try:
                    # Parse JSON message
                    data = json.loads(message)
                    
                    # Process the routine (same logic as POST endpoint)
                    result = self.process_routine(data["data"])
                    
                    # Optionally send response back through websocket
                    await websocket.send(json.dumps(result))
                    print(f"Sent response: {result}")
                    
                except json.JSONDecodeError as e:
                    print(f"Invalid JSON received: {e}")
                except Exception as e:
                    print(f"Error handling message: {e}")


async def main():
    # WebSocket server address to connect to
    WS_URL = "wss://routineholoplannerworker.neoventix.workers.dev"
    
    client = WebSocketClient(WS_URL)
    
    # Initialize ROS in main thread before async operations
    client.init_ros()
    
    # Start listening to websocket
    try:
        await client.listen()
    except Exception as e:
        print(f"WebSocket connection error: {e}")
        # Optionally implement reconnection logic here
        await asyncio.sleep(5)  # Wait before retry


if __name__ == "__main__":
    asyncio.run(main())
