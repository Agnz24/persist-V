from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict
import time
import uuid
from datetime import datetime

app = FastAPI(title="POS Multi-Agent System", version="0.1.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class DecisionRequest(BaseModel):
    user_input: str
    context: Dict = {
        "recovery_score": 50,
        "consecutive_work_days": 5,
        "weather": "clear"
    }

class AgentResponse(BaseModel):
    agent_name: str
    perspective: str
    recommendation: str
    weight: float
    reasoning: str

class DecisionResponse(BaseModel):
    request_id: str
    user_input: str
    agent_responses: List[AgentResponse]
    final_decision: str
    reasoning: str
    paei_weights: Dict[str, float]
    latency_ms: int

# Child Agents
class TaskAgent:
    """Producer perspective - What needs to get done?"""
    
    async def analyze(self, user_input: str, context: Dict) -> AgentResponse:
        if "afternoon off" in user_input.lower() or "break" in user_input.lower():
            recommendation = "You have 3 urgent tasks due today - recommend completing them first"
            reasoning = "Pending deliverables require attention to maintain productivity"
        elif "meeting" in user_input.lower():
            recommendation = "Schedule meeting during your productive hours (10 AM - 12 PM)"
            reasoning = "Morning hours show highest task completion rates"
        else:
            recommendation = "Focus on your top-priority tasks first"
            reasoning = "Maximize output by tackling high-impact items"
        
        return AgentResponse(
            agent_name="Task Agent",
            perspective="Producer",
            recommendation=recommendation,
            weight=1.0,
            reasoning=reasoning
        )

class CalendarAgent:
    """Administrator perspective - What's structured and scheduled?"""
    
    async def analyze(self, user_input: str, context: Dict) -> AgentResponse:
        weather = context.get("weather", "clear")
        
        if "afternoon off" in user_input.lower():
            recommendation = "Your schedule shows back-to-back meetings until 5 PM"
            reasoning = "Commitments require your presence; rescheduling would affect 4 stakeholders"
        else:
            recommendation = f"Weather is {weather} - good for outdoor tasks if planned"
            reasoning = "Calendar shows 2-hour window between 2-4 PM"
        
        return AgentResponse(
            agent_name="Calendar Agent",
            perspective="Administrator",
            recommendation=recommendation,
            weight=1.0,
            reasoning=reasoning
        )

class ContextAgent:
    """Integrator perspective - What supports well-being?"""
    
    async def analyze(self, user_input: str, context: Dict) -> AgentResponse:
        recovery = context.get("recovery_score", 50)
        days_worked = context.get("consecutive_work_days", 5)
        
        weight_multiplier = 1.0
        if recovery < 40:
            weight_multiplier = 2.0
        if days_worked > 5:
            weight_multiplier *= 1.5
        
        if recovery < 40:
            recommendation = f"Recovery at {recovery}% (low) after {days_worked} consecutive work days - rest is critical"
            reasoning = "Sustained low recovery increases burnout risk and decreases long-term performance"
        elif days_worked > 6:
            recommendation = f"You've worked {days_worked} days straight - taking a break will restore creativity"
            reasoning = "Extended work periods without rest reduce cognitive function and decision quality"
        else:
            recommendation = "Your recovery metrics are healthy - sustainable to continue"
            reasoning = f"Recovery at {recovery}% with {days_worked} work days is within optimal range"
        
        return AgentResponse(
            agent_name="Context Agent",
            perspective="Integrator",
            recommendation=recommendation,
            weight=weight_multiplier,
            reasoning=reasoning
        )

class EntrepreneurAgent:
    """Entrepreneur perspective - What serves the long-term vision?"""
    
    async def analyze(self, user_input: str, context: Dict) -> AgentResponse:
        recovery = context.get("recovery_score", 50)
        
        if "afternoon off" in user_input.lower() and recovery < 40:
            recommendation = "Breaks fuel creativity and strategic thinking - essential for innovation"
            reasoning = "Long-term success requires sustainable energy management and fresh perspectives"
        else:
            recommendation = "Consider how today's work aligns with quarterly goals"
            reasoning = "Short-term tasks should ladder up to strategic objectives"
        
        weight = 1.5 if recovery < 40 else 1.0
        
        return AgentResponse(
            agent_name="Entrepreneur Agent",
            perspective="Entrepreneur",
            recommendation=recommendation,
            weight=weight,
            reasoning=reasoning
        )

# Parent Agent
class ParentAgent:
    def __init__(self):
        self.task_agent = TaskAgent()
        self.calendar_agent = CalendarAgent()
        self.context_agent = ContextAgent()
        self.entrepreneur_agent = EntrepreneurAgent()
    
    async def process(self, user_input: str, context: Dict) -> DecisionResponse:
        t0 = time.perf_counter()
        request_id = str(uuid.uuid4())
        
        task_response = await self.task_agent.analyze(user_input, context)
        calendar_response = await self.calendar_agent.analyze(user_input, context)
        context_response = await self.context_agent.analyze(user_input, context)
        entrepreneur_response = await self.entrepreneur_agent.analyze(user_input, context)
        
        agent_responses = [
            task_response,
            calendar_response,
            context_response,
            entrepreneur_response
        ]
        
        final_decision = self._synthesize_paei(user_input, agent_responses, context)
        
        latency_ms = int((time.perf_counter() - t0) * 1000)
        
        return DecisionResponse(
            request_id=request_id,
            user_input=user_input,
            agent_responses=agent_responses,
            final_decision=final_decision["decision"],
            reasoning=final_decision["reasoning"],
            paei_weights=final_decision["weights"],
            latency_ms=latency_ms
        )
    
    def _synthesize_paei(self, user_input: str, responses: List[AgentResponse], context: Dict) -> Dict:
        recovery = context.get("recovery_score", 50)
        days_worked = context.get("consecutive_work_days", 5)
        
        producer_weight = responses[0].weight * (1.0 if recovery > 60 else 0.5)
        admin_weight = responses[1].weight * 1.0
        integrator_weight = responses[2].weight * (1.0 if recovery > 60 else 2.0)
        entrepreneur_weight = responses[3].weight * (1.5 if recovery < 40 else 1.0)
        
        weights = {
            "Producer": producer_weight,
            "Administrator": admin_weight,
            "Integrator": integrator_weight,
            "Entrepreneur": entrepreneur_weight
        }
        
        if "afternoon off" in user_input.lower():
            if recovery < 40 or days_worked > 6:
                decision = "Take the afternoon off after completing your 3 urgent tasks (estimated 2 hours)"
                reasoning = (
                    f"Your Producer side (weight {producer_weight:.1f}) says push through, "
                    f"and Administrator (weight {admin_weight:.1f}) notes your commitments. "
                    f"However, your Integrator (weight {integrator_weight:.1f}) and "
                    f"Entrepreneur (weight {entrepreneur_weight:.1f}) perspectives highlight that "
                    f"with {recovery}% recovery after {days_worked} work days, rest is critical "
                    f"for sustained performance and creativity. "
                    f"Recommendation: Finish urgent items, then disconnect to recharge."
                )
            else:
                decision = "Complete today's scheduled work, but plan rest for this weekend"
                reasoning = (
                    f"Your recovery ({recovery}%) and work pattern ({days_worked} days) "
                    f"are sustainable. Producer (weight {producer_weight:.1f}) and "
                    f"Administrator (weight {admin_weight:.1f}) perspectives suggest completing "
                    f"today's commitments, while scheduling proactive rest before you reach depletion."
                )
        else:
            decision = "Proceed with your planned schedule, monitoring energy levels"
            reasoning = (
                f"All PAEI perspectives are balanced (P:{producer_weight:.1f}, "
                f"A:{admin_weight:.1f}, E:{entrepreneur_weight:.1f}, I:{integrator_weight:.1f}). "
                f"Current context supports continuing with scheduled activities."
            )
        
        return {
            "decision": decision,
            "reasoning": reasoning,
            "weights": weights
        }

parent_agent = ParentAgent()

@app.get("/")
async def root():
    return {
        "message": "POS Multi-Agent System API",
        "version": "0.1.0",
        "endpoints": {
            "health": "/health",
            "decision": "/ai/decision (POST)"
        }
    }

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "0.1.0"
    }

@app.post("/ai/decision", response_model=DecisionResponse)
async def make_decision(req: DecisionRequest):
    try:
        result = await parent_agent.process(req.user_input, req.context)
        
        print({
            "level": "info",
            "request_id": result.request_id,
            "route": "/ai/decision",
            "latency_ms": result.latency_ms,
            "agents_activated": len(result.agent_responses),
            "paei_weights": result.paei_weights
        })
        
        return result
        
    except Exception as e:
        print({
            "level": "error",
            "route": "/ai/decision",
            "error": str(e)
        })
        raise HTTPException(
            status_code=500,
            detail=f"Decision processing failed: {str(e)}"
        )
