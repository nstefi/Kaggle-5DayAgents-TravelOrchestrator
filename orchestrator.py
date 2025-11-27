"""
Sequential Orchestrator: Coordinates parallel agents and manages human approval
Core of the Travel Orchestrator system
"""
import asyncio
import random
from typing import Dict, Any
from agents.flight_agent import FlightAgent
from agents.hotel_agent import HotelAgent
from services.session_service import InMemorySessionService
import structlog

logger = structlog.get_logger()

class TravelOrchestrator:
    """Sequential orchestrator with parallel agent execution"""
    
    def __init__(self):
        self.flight_agent = FlightAgent()
        self.hotel_agent = HotelAgent()
        self.session_service = InMemorySessionService()
        logger.info("orchestrator_initialized")
    
    async def process_travel_request(self, user_id: str, query: Dict[str, Any]) -> str:
        """
        Main sequential workflow:
        1. Create session
        2. Launch parallel flight/hotel searches
        3. Analyze combined results
        4. Request human approval
        5. Execute bookings (mocked)
        """
        # Step 1: Create session
        session_id = self.session_service.create_session(user_id, query)
        logger.info("travel_request_start", session_id=session_id, user_id=user_id)
        
        # Step 2: Parallel agent execution
        self.session_service.update_state(session_id, "researching")
        flight_task = self.flight_agent.execute(query, session_id)
        hotel_task = self.hotel_agent.execute(query, session_id)
        
        # Wait for both agents to complete
        flight_results, hotel_results = await asyncio.gather(
            flight_task, hotel_task, return_exceptions=True
        )
        
        # Handle any errors
        if isinstance(flight_results, Exception):
            logger.error("flight_agent_failed", session_id=session_id, error=str(flight_results))
            flight_results = {"status": "failed", "error": str(flight_results)}
        
        if isinstance(hotel_results, Exception):
            logger.error("hotel_agent_failed", session_id=session_id, error=str(hotel_results))
            hotel_results = {"status": "failed", "error": str(hotel_results)}
        
        # Step 3: Store results and move to approval
        # Auto-select top recommendations for the demo
        selected_items = {
            "flight": flight_results.get("top_recommendation") if isinstance(flight_results, dict) else None,
            "hotel": hotel_results.get("top_recommendation") if isinstance(hotel_results, dict) else None
        }

        self.session_service.update_state(session_id, "awaiting_approval", {
            "results": {
                "flights": flight_results,
                "hotels": hotel_results
            },
            "selected": selected_items
        })
        
        logger.info("approval_requested", session_id=session_id)
        return session_id
    
    def update_session_selection(self, session_id: str, flight: Dict[str, Any], hotel: Dict[str, Any]):
        """Update session with user-selected options"""
        self.session_service.update_state(session_id, "awaiting_approval", {
            "selected": {
                "flight": flight,
                "hotel": hotel
            }
        })
        logger.info("user_selection_updated", session_id=session_id)

    def grant_approval(self, session_id: str) -> Dict[str, Any]:
        """Human approves the plan - sequential booking begins"""
        self.session_service.grant_approval(session_id)
        
        # Step 5: Execute bookings (mocked)
        session = self.session_service.get_session(session_id)
        if not session:
            return {"status": "error", "message": "Session not found"}
        
        logger.info("booking_execution_start", session_id=session_id)
        
        # Here you would add actual booking logic
        # For now, we simulate the booking process
        booking_result = self._simulate_booking(session)
        
        self.session_service.update_state(session_id, "completed", {
            "booking_confirmation": booking_result
        })
        
        logger.info("booking_complete", session_id=session_id)
        return {
            "status": "success",
            "session_id": session_id,
            "confirmation": booking_result
        }
    
    def _simulate_booking(self, session: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate the sequential booking process"""
        
        flight = session["selected"].get("flight")
        hotel = session["selected"].get("hotel")
        
        flight_cost = flight.get('price', 0) if flight else 0
        hotel_cost = hotel.get('price_per_night', 0) * 3 if hotel else 0 # Approx 3 nights
        total_cost = flight_cost + hotel_cost

        return {
            "flight_booked": flight,
            "hotel_booked": hotel,
            "total_cost": f"{total_cost:.2f} {flight.get('currency', 'USD') if flight else 'USD'}",
            "confirmation_code": f"TVC-{random.randint(10000, 99999)}"
        }