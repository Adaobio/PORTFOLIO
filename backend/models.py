from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime

class AgentConfig(BaseModel):
    name: str
    role: str
    description: str
    goals: Optional[List[str]] = None
    tools: Optional[List[Dict[str, Any]]] = None

class SystemConfig(BaseModel):
    name: str
    agents: List[AgentConfig]

class TaskStep(BaseModel):
    step_id: int
    agent_name: str
    instruction: str
    status: str = "pending" # pending, in_progress, completed, failed
    output: Optional[str] = None

class SimulationRun(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str
    user_task: str
    status: str = "running" # running, completed
    plan: List[TaskStep] = []
    logs: List[Dict[str, Any]] = [] # {timestamp, agent, message}
    artifacts: List[Dict[str, Any]] = [] # {type, content, creator}
    created_at: datetime = Field(default_factory=datetime.now)

class RunRequest(BaseModel):
    task: str
