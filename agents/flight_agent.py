"""
Flight Search Agent - runs in parallel with HotelAgent
"""
from typing import Dict, Any
import config
from services.mock_apis import MockFlightAPI
from services.amadeus_service import AmadeusFlightAPI
from agents.base_agent import BaseAgent

class FlightAgent(BaseAgent):
    """Parallel agent for flight search and analysis"""
    
    def __init__(self):
        super().__init__(name="FlightAgent", role="Flight Search & Booking", use_search=True)
        
        if config.USE_REAL_APIS:
            self.logger.info("using_real_amadeus_api")
            self.api = AmadeusFlightAPI()
        else:
            self.logger.info("using_mock_flight_api")
            self.api = MockFlightAPI()
    
    async def execute(self, query: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        """Search for flights based on user query"""
        self.logger.info("flight_search_start", session_id=session_id)
        
        # Extract parameters
        origin = query.get("origin", "YYZ")
        destination = query.get("destination", "CLJ")
        date = query.get("departure_date", "2025-12-15")
        
        # Parallel API call
        flights = await self.api.search_flights(
            origin=origin,
            destination=destination,
            departure_date=date,
            adults=query.get("travelers", 1),
            currency=query.get("currency", config.DEFAULT_CURRENCY)
        )
        
        # LLM-based analysis using Gemini
        analysis = await self.analyze_with_llm(
            prompt=f"Analyze these flight options from {origin} to {destination} on {date}. DO NOT list the flight options again in your response. Provide ONLY a 'Key Observations' section and a 'Recommendation' section based on price, duration, stops, and availability. When recommending a flight, refer to it by its index in the list as 'Option X' (e.g. Option 1, Option 2) along with the flight number.",
            data=flights
        )
        
        self.logger.info("flight_search_complete", session_id=session_id, results=len(flights))
        
        return {
            "agent": self.name,
            "status": "success",
            "results": flights,
            "analysis": analysis,
            "top_recommendation": flights[0] if flights else None
        }
