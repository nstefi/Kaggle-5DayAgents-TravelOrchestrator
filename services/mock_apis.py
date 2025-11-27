"""
Mock Travel APIs that return realistic data
Same interface as real Amadeus/Booking.com APIs
"""
import asyncio
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import structlog
from config import MOCK_RESPONSE_DELAY

logger = structlog.get_logger()

class MockFlightAPI:
    """Simulates Amadeus Flight Offers Search API"""
    
    async def search_flights(self, origin: str, destination: str, 
                           departure_date: str, adults: int = 1, currency: str = "CAD") -> List[Dict[str, Any]]:
        """Mock flight search - returns 3 realistic options"""
        await asyncio.sleep(MOCK_RESPONSE_DELAY)
        
        airlines = ["AA", "UA", "DL", "BA", "AF"]
        flights = []
        
        for i in range(3):
            base_price = random.randint(300, 900)
            num_stops = random.choice([0, 1])
            segments = []
            
            dep_hour = random.randint(6, 20)
            
            # First Segment
            seg1_dep = f"{departure_date}T{dep_hour:02d}:00:00"
            seg1_arr = f"{departure_date}T{dep_hour+3:02d}:30:00"
            
            if num_stops == 0:
                # Direct
                segments.append({
                    "carrier": "XX", "number": "101",
                    "origin": origin, "destination": destination,
                    "departure": seg1_dep, "arrival": seg1_arr,
                    "duration": "PT3H30M"
                })
                total_duration = "PT3H30M"
            else:
                # 1 Stop
                layover_city = random.choice(["ORD", "DFW", "LHR"])
                segments.append({
                    "carrier": "XX", "number": "101",
                    "origin": origin, "destination": layover_city,
                    "departure": seg1_dep, "arrival": seg1_arr,
                    "duration": "PT3H30M"
                })
                # Second Segment
                seg2_dep = f"{departure_date}T{dep_hour+5:02d}:00:00" # 1.5h layover
                seg2_arr = f"{departure_date}T{dep_hour+8:02d}:00:00"
                segments.append({
                    "carrier": "XX", "number": "102",
                    "origin": layover_city, "destination": destination,
                    "departure": seg2_dep, "arrival": seg2_arr,
                    "duration": "PT3H"
                })
                total_duration = "PT8H"

            flights.append({
                "id": f"FLIGHT-{random.randint(1000, 9999)}",
                "airline": random.choice(airlines),
                "flight_number": f"{random.randint(100, 999)}",
                "origin": origin,
                "destination": destination,
                "departure": segments[0]["departure"],
                "arrival": segments[-1]["arrival"],
                "duration": total_duration,
                "price": base_price + i * 50,
                "currency": currency,
                "seats_available": random.randint(2, 9),
                "stops": num_stops,
                "segments": segments,
                "booking_url": f"https://book.flight.example/{random.randint(10000, 99999)}"
            })
        
        logger.info("mock_flight_search", origin=origin, destination=destination, results=len(flights))
        return sorted(flights, key=lambda x: x["price"])

class MockHotelAPI:
    """Simulates Booking.com or SerpAPI for hotel search"""
    
    async def search_hotels(self, city: str, check_in: str, check_out: str, 
                          guests: int = 1) -> List[Dict[str, Any]]:
        """Mock hotel search - returns 3 realistic options"""
        await asyncio.sleep(MOCK_RESPONSE_DELAY)
        
        hotel_chains = ["Marriott", "Hilton", "Hyatt", "IHG", "Sheraton"]
        hotels = []
        
        for i in range(3):
            base_price = random.randint(120, 400)
            hotels.append({
                "id": f"HOTEL-{random.randint(1000, 9999)}",
                "name": f"{random.choice(hotel_chains)} {city}",
                "address": f"{random.randint(100, 999)} Main Street, {city}",
                "rating": round(random.uniform(3.5, 4.9), 1),
                "reviews": random.randint(100, 5000),
                "price_per_night": base_price + i * 30,
                "total_price": (base_price + i * 30) * 3,  # 3 night default
                "amenities": random.sample(["wifi", "gym", "pool", "spa", "breakfast"], 3),
                "booking_url": f"https://book.hotel.example/{random.randint(10000, 99999)}"
            })
        
        logger.info("mock_hotel_search", city=city, results=len(hotels))
        return sorted(hotels, key=lambda x: x["price_per_night"])