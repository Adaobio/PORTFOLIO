from fastapi import FastAPI, APIRouter
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from models import RunRequest, SimulationRun
from orchestrator import Orchestrator

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

app = FastAPI()
api_router = APIRouter(prefix="/api")

orchestrator = Orchestrator()

@api_router.get("/")
async def root():
    return {"message": "Emergent Multimodal System Operational"}

@api_router.post("/run", response_model=SimulationRun)
async def start_run(request: RunRequest):
    return await orchestrator.create_run(request.task)

@api_router.get("/run/{run_id}")
async def get_run_status(run_id: str):
    run = await orchestrator.get_run(run_id)
    if run:
        return run
    return {"error": "Run not found"}

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
