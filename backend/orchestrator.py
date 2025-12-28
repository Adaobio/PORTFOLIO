import uuid
import asyncio
from models import SimulationRun, TaskStep
from agent_engine import AgentEngine
from motor.motor_asyncio import AsyncIOMotorClient
import os
import json
from datetime import datetime

class Orchestrator:
    def __init__(self):
        self.engine = AgentEngine()
        self.mongo_url = os.environ['MONGO_URL']
        self.client = AsyncIOMotorClient(self.mongo_url)
        self.db = self.client[os.environ['DB_NAME']]

    async def create_run(self, user_task: str) -> SimulationRun:
        run_id = str(uuid.uuid4())
        
        # 1. Ask Architect to plan
        architect_prompt = f"""
        User Task: {user_task}
        
        Available Agents: {list(self.engine.agents.keys())}
        
        Create a step-by-step plan to accomplish this task using the available agents.
        Return ONLY a valid JSON array of objects with fields: "step_id" (int), "agent_name" (str), "instruction" (str).
        Example:
        [
            {{"step_id": 1, "agent_name": "ReasoningAgent", "instruction": "Analyze requirements..."}},
            {{"step_id": 2, "agent_name": "WritingAgent", "instruction": "Write draft..."}}
        ]
        """
        
        plan_str = await self.engine.run_agent("ArchitectAgent", architect_prompt)
        
        # Clean up json
        try:
            # simple cleanup for markdown code blocks
            if "```json" in plan_str:
                plan_str = plan_str.split("```json")[1].split("```")[0]
            elif "```" in plan_str:
                plan_str = plan_str.split("```")[1].split("```")[0]
                
            plan_data = json.loads(plan_str)
            steps = [TaskStep(**s) for s in plan_data]
        except Exception as e:
            # Fallback plan
            print(f"Failed to parse plan: {plan_str}")
            steps = [
                TaskStep(step_id=1, agent_name="ReasoningAgent", instruction=f"Analyze: {user_task}"),
                TaskStep(step_id=2, agent_name="WritingAgent", instruction=f"Execute: {user_task}")
            ]
            
        run = SimulationRun(id=run_id, user_task=user_task, plan=steps)
        
        # Save to DB
        # Need to dump model to dict and handle datetime
        doc = run.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await self.db.runs.insert_one(doc)
        
        # Start background execution
        asyncio.create_task(self.execute_run(run_id))
        
        return run

    async def execute_run(self, run_id: str):
        run_data = await self.db.runs.find_one({"id": run_id})
        if not run_data:
            return
            
        plan = run_data['plan'] 
        context = ""
        
        for step_dict in plan:
            # step_dict is already a dict in mongo
            step = TaskStep(**step_dict)
            
            # Update status to in_progress
            await self.db.runs.update_one(
                {"id": run_id, "plan.step_id": step.step_id},
                {"$set": {"plan.$.status": "in_progress"}}
            )
            
            # Log start
            await self._log(run_id, "System", f"Starting step {step.step_id} with {step.agent_name}")
            
            # Execute
            output = await self.engine.run_agent(step.agent_name, step.instruction, context)
            
            # Update context
            context += f"\n\nOutput from {step.agent_name}:\n{output}"
            
            # Update status to completed
            await self.db.runs.update_one(
                {"id": run_id, "plan.step_id": step.step_id},
                {"$set": {
                    "plan.$.status": "completed",
                    "plan.$.output": output
                }}
            )
            
            # Log end
            await self._log(run_id, step.agent_name, f"Completed step {step.step_id}")
            await self._save_artifact(run_id, step.agent_name, output)

        await self.db.runs.update_one({"id": run_id}, {"$set": {"status": "completed"}})

    async def _log(self, run_id: str, agent: str, message: str):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": agent,
            "message": message
        }
        await self.db.runs.update_one({"id": run_id}, {"$push": {"logs": entry}})

    async def _save_artifact(self, run_id: str, creator: str, content: str):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "creator": creator,
            "content": content,
            "type": "text"
        }
        await self.db.runs.update_one({"id": run_id}, {"$push": {"artifacts": entry}})
        
    async def get_run(self, run_id: str):
        return await self.db.runs.find_one({"id": run_id}, {"_id": 0})
