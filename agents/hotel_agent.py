"""
Hotel Search Agent - runs in parallel with FlightAgent
"""
from typing import Dict, Any
from services.mock_apis import MockHotelAPI
from agents.base_agent import BaseAgent

class HotelAgent(BaseAgent):
    """Parallel agent for hotel search and analysis"""
    
    def __init__(self):
        super().__init__(name="HotelAgent", role="Hotel Search & Booking", use_search=True)
        self.api = MockHotelAPI()
    
    async def execute(self, query: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        """Search for hotels based on user query"""
        self.logger.info("hotel_search_start", session_id=session_id)
        
        # Extract parameters
        destination = query.get("destination", "LAX")
        check_in = query.get("check_in", "2024-12-15")
        check_out = query.get("check_out", "2024-12-18")
        
        # Calculate check-out date if not provided
        from datetime import datetime, timedelta
        if "check_out" not in query:
            check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
            check_out_date = check_in_date + timedelta(days=3)
            check_out = check_out_date.strftime("%Y-%m-%d")
        
        # Parallel API call
        hotels = await self.api.search_hotels(
            city=destination,
            check_in=check_in,
            check_out=check_out,
            guests=query.get("travelers", 1)
        )
        
        # LLM-based analysis using Gemini
        analysis = await self.analyze_with_llm(
            prompt=f"Analyze these hotel options in {destination} from {check_in} to {check_out}. DO NOT list the hotel options again in your response. Provide ONLY a 'Key Observations' section and a 'Recommendation' section based on price per night, ratings, reviews, amenities, and location. When recommending a hotel, refer to it by its index in the list as 'Option X' (e.g. Option 1, Option 2) along with the hotel name.",
            data=hotels
        )
        
        self.logger.info("hotel_search_complete", session_id=session_id, results=len(hotels))
        
        return {
            "agent": self.name,
            "status": "success",
            "results": hotels,
            "analysis": analysis,
            "top_recommendation": hotels[0] if hotels else None
        }