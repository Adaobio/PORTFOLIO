import yaml
import os
from pathlib import Path
from models import SystemConfig, AgentConfig
from emergentintegrations.llm.chat import LlmChat, UserMessage
from dotenv import load_dotenv

load_dotenv()

class AgentEngine:
    def __init__(self):
        self.config = self._load_config()
        self.agents = {a.name: a for a in self.config.agents}
        self.api_key = os.environ.get("EMERGENT_LLM_KEY")

    def _load_config(self) -> SystemConfig:
        with open("/app/emergent_multimodal_system.yaml", "r") as f:
            data = yaml.safe_load(f)
        
        agents = []
        for a in data.get("agents", []):
            agents.append(AgentConfig(**a))
            
        return SystemConfig(name=data["system"]["name"], agents=agents)

    async def run_agent(self, agent_name: str, instruction: str, context: str = "") -> str:
        agent_conf = self.agents.get(agent_name)
        if not agent_conf:
            return f"Error: Agent {agent_name} not found."

        system_prompt = f"""You are {agent_conf.name}.
Role: {agent_conf.role}
Description: {agent_conf.description}
Goals: {agent_conf.goals}

You are part of the {self.config.name}.
Respond to the instruction based on your role.
"""
        
        chat = LlmChat(
            api_key=self.api_key,
            session_id=f"session-{agent_name}",
            system_message=system_prompt
        ).with_model("openai", "gpt-4o")

        user_msg = UserMessage(text=f"Context: {context}\n\nInstruction: {instruction}")
        
        try:
            response = await chat.send_message(user_msg)
            return response.text
        except Exception as e:
            return f"Error running agent: {str(e)}"
