"""
Real implementation of Flight API using Amadeus for Developers
"""
from typing import List, Dict, Any
from amadeus import Client, ResponseError
import structlog
from config import AMADEUS_CLIENT_ID, AMADEUS_CLIENT_SECRET

logger = structlog.get_logger()

class AmadeusFlightAPI:
    """Real flight search using Amadeus API"""
    
    def __init__(self):
        if not AMADEUS_CLIENT_ID or not AMADEUS_CLIENT_SECRET:
            logger.warning("amadeus_credentials_missing")
            self.client = None
        else:
            try:
                self.client = Client(
                    client_id=AMADEUS_CLIENT_ID,
                    client_secret=AMADEUS_CLIENT_SECRET
                )
                logger.info("amadeus_client_initialized")
            except Exception as e:
                logger.error("amadeus_init_failed", error=str(e))
                self.client = None

    async def search_flights(self, origin: str, destination: str, 
                           departure_date: str, adults: int = 1, currency: str = "CAD") -> List[Dict[str, Any]]:
        """
        Search for real flights using Amadeus
        Maps Amadeus response to our simplified internal format
        """
        if not self.client:
            logger.error("amadeus_client_not_ready")
            return []

        try:
            # Amadeus SDK is synchronous, but running in async context
            # In production, might want to run in thread pool, but for now direct call is okay
            # or utilize asyncio.to_thread if blocking becomes an issue
            response = self.client.shopping.flight_offers_search.get(
                originLocationCode=origin,
                destinationLocationCode=destination,
                departureDate=departure_date,
                adults=adults,
                currencyCode=currency,
                max=5  # Limit to 5 results for the demo
            )
            
            return self._map_results(response.data, origin, destination)
            
        except ResponseError as error:
            logger.error("amadeus_search_failed", error=error)
            return []
        except Exception as e:
            logger.error("amadeus_unexpected_error", error=str(e))
            return []

    def _map_results(self, amadeus_results: List[Any], origin: str, destination: str) -> List[Dict[str, Any]]:
        """Transform Amadeus complex response to our simple format"""
        simplified_flights = []
        
        for offer in amadeus_results:
            try:
                # Extract first itinerary (outbound)
                itinerary = offer['itineraries'][0]
                segments = itinerary['segments']
                
                # Build list of all segments
                flight_segments = []
                total_duration = itinerary.get('duration', 'N/A')
                
                for segment in segments:
                    flight_segments.append({
                        "carrier": segment['carrierCode'],
                        "number": segment['number'],
                        "departure": segment['departure']['at'],
                        "arrival": segment['arrival']['at'],
                        "origin": segment['departure']['iataCode'],
                        "destination": segment['arrival']['iataCode'],
                        "duration": segment['duration']
                    })

                first_segment = segments[0]
                last_segment = segments[-1]
                
                # Airline code (validating carrier)
                airline = offer.get('validatingAirlineCodes', ['UNK'])[0]
                
                # Price
                price = float(offer['price']['total'])
                currency = offer['price']['currency']
                
                flight = {
                    "id": offer['id'],
                    "airline": airline,
                    "flight_number": f"{first_segment['carrierCode']}{first_segment['number']}",
                    "origin": origin,
                    "destination": destination,
                    "departure": first_segment['departure']['at'],
                    "arrival": last_segment['arrival']['at'],
                    "duration": total_duration,
                    "price": price,
                    "currency": currency,
                    "seats_available": int(offer['numberOfBookableSeats']),
                    "stops": len(segments) - 1,
                    "segments": flight_segments,
                    "booking_url": "https://www.amadeus.net/" 
                }
                simplified_flights.append(flight)
                
            except (KeyError, IndexError) as e:
                logger.warning("amadeus_parsing_error", error=str(e))
                continue
                
        return simplified_flights

