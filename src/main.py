#!/usr/bin/env python
from typing import List
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import rospy
import uvicorn
from pydantic import BaseModel
from navigation_msgs.srv import follow_routine as follow_routine_srv, follow_routineRequest
from navigation_msgs.msg import vector3, node
app = FastAPI()

origins = ["*"]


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


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/walk")
async def main(routine: Routine, request: Request):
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
        v.y = p.z
        v.z = 0.0
        req.line.append(v)
        
        
    print(req)
    print(routine)
    
    res = request.app.state.follow_service(req)
    return {"status": res.received}



if __name__ == "__main__":
    rospy.init_node("routine_orchestator")
    rospy.wait_for_service("/routine_follower/follow")
    app.state.follow_service = rospy.ServiceProxy("/routine_follower/follow", follow_routine_srv)
    uvicorn.run(app, host="0.0.0.0", port=8080)