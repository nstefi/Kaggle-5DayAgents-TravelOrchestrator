"""
Travel Orchestrator - Main Entry Point
Run this file to test the multi-agent system
"""
import asyncio
import json
import sys
import io
import structlog
import config
from orchestrator import TravelOrchestrator
from services.session_service import InMemorySessionService

# Configure logging to file and console
# Clear the log file at start of run
with open("orchestrator.log", "w") as f:
    f.write("")

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ],
    logger_factory=structlog.PrintLoggerFactory(file=open("orchestrator.log", "a"))
)

# Fix Windows console encoding for emojis
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

class Tee(object):
    """
    A helper class to duplicate stdout to a file
    so we can capture the exact terminal output (transcript).
    """
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, "w", encoding="utf-8")

    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
        self.log.flush()  # Ensure immediate write to file

    def flush(self):
        self.terminal.flush()
        self.log.flush()
    
    def close(self):
        if not self.log.closed:
            self.log.close()

# Global Tee instance to be used for manual logging of user input
tee_logger = None

def get_user_selection(prompt: str, max_val: int) -> int:
    """Helper to get valid integer input from user"""
    while True:
        try:
            print(prompt, end="") # Use print instead of input() prompt to capture it via Tee
            sys.stdout.flush()
            user_input = input().strip()
            
            # Manually log the user's input since input() doesn't write to stdout
            if tee_logger:
                tee_logger.log.write(f"{user_input}\n")
                tee_logger.log.flush()
            
            if not user_input:
                continue
                
            val = int(user_input)
            if 1 <= val <= max_val:
                return val
            else:
                print(f"   ❌ Please enter a number between 1 and {max_val}.")
        except ValueError:
            print("   ❌ Invalid input. Please enter a number.")

def format_table(rows: list) -> list:
    """Aligns markdown table columns"""
    if not rows:
        return []
        
    # Parse all rows into cells
    parsed_rows = []
    max_widths = []
    
    for row in rows:
        # Split by pipe, remove first and last empty strings from split
        cells = [c.strip() for c in row.strip().split('|')]
        if len(cells) > 0 and cells[0] == '': cells.pop(0)
        if len(cells) > 0 and cells[-1] == '': cells.pop(-1)
        parsed_rows.append(cells)
        
        # Update max widths (skip separator lines like ---)
        # We only update widths based on content, not the separator line itself initially
        # But we need to initialize max_widths size based on the first row
        if len(cells) > len(max_widths):
            max_widths.extend([0] * (len(cells) - len(max_widths)))
            
        if not all(c.replace('-', '').replace(':', '') == '' for c in cells):
            for i, cell in enumerate(cells):
                max_widths[i] = max(max_widths[i], len(cell))
    
    # Rebuild rows
    formatted = []
    for cells in parsed_rows:
        # Check if separator row
        is_separator = all(c.replace('-', '').replace(':', '') == '' for c in cells)
        
        formatted_cells = []
        for i, cell in enumerate(cells):
            if i < len(max_widths):
                width = max_widths[i]
                if is_separator:
                    formatted_cells.append('-' * width)
                else:
                    formatted_cells.append(cell.ljust(width))
        
        formatted.append(f"| {' | '.join(formatted_cells)} |")
        
    return formatted

def format_ai_analysis(text: str) -> str:
    """Clean up Markdown formatting for console display"""
    if not text:
        return ""
    
    # Replace bold (**text**) with just text
    text = text.replace("**", "")
    
    lines = text.split('\n')
    formatted_lines = []
    
    # Logic to detect and format tables
    table_buffer = []
    in_table = False
    
    for line in lines:
        stripped = line.strip()
        
        # Simple table detection: starts and ends with | and has at least one internal |
        is_table_row = stripped.startswith('|') and stripped.endswith('|') and stripped.count('|') >= 2
        
        if is_table_row:
            table_buffer.append(line)
            in_table = True
        else:
            if in_table:
                # End of table, process buffer
                formatted_lines.extend(format_table(table_buffer))
                table_buffer = []
                in_table = False
            
            # Normal line processing
            stripped_line = line.lstrip()
            if stripped_line.startswith('* '):
                # Preserve indentation but switch bullet
                indent = line[:len(line) - len(stripped_line)]
                formatted_lines.append(f"{indent}• {stripped_line[2:]}")
            else:
                formatted_lines.append(line)
    
    # Flush remaining table buffer if any
    if in_table:
        formatted_lines.extend(format_table(table_buffer))
        
    return "\n".join(formatted_lines)

async def main():
    global tee_logger
    
    # Initialize Tee logger to capture transcript
    tee_logger = Tee("console_output.txt")
    original_stdout = sys.stdout
    sys.stdout = tee_logger
    
    try:
        """Demo the Travel Orchestrator"""
        print("🌍 Travel Orchestrator - Multi-Agent Demo")
        print("="*50)
        
        # Initialize orchestrator
        orchestrator = TravelOrchestrator()
        
        # Sample travel query
        query = {
            "origin": "YYZ",
            "destination": "PVR",  # Amadeus requires IATA airport codes (Puerto Vallarta)
            "departure_date": "2025-12-15",
            "check_in": "2025-12-15",
            "check_out": "2025-12-22",
            "travelers": 2,
            "budget": 2000,
            "currency": "CAD"
        }
        
        # Step 1: Process request (parallel agents run)
        print("\n1️⃣ Processing travel request...")
        session_id = await orchestrator.process_travel_request("user_123", query)
        print(f"   ✅ Session created: {session_id}")
        
        # Step 2: Review results (this would be your UI)
        print("\n2️⃣ Agent results ready. Review in 'pending_approvals':")
        pending = orchestrator.session_service.get_pending_approvals()
        
        # Since we know we only have one session in this demo, we can grab it directly
        session_data = pending.get(session_id)
        if not session_data:
            print("❌ Error: Session not found.")
            return

        print(f"   📋 Session: {session_id}")
        
        # --- Flight Selection ---
        flights = session_data['results']['flights']
        
        # Extract analysis if available
        flight_analysis = ""
        if isinstance(flights, dict):
            flight_analysis = flights.get('analysis', '')
            if 'results' in flights:
                flight_list = flights.get('results', [])
            else:
                flight_list = []
        elif isinstance(flights, list):
            flight_list = flights
        else:
            flight_list = []

        print(f"\n   ✈️  Flights found: {len(flight_list)}")
        
        if flight_list:
            # print(f"\n      Debug: Found {len(flight_list)} flights. IDs: {[f.get('id') for f in flight_list]}")
            print("\n      Detailed Flight Options:")
            
            # Also saving to flight_results.txt (kept from previous request)
            with open("flight_results.txt", "w", encoding="utf-8") as f_out:
                f_out.write(f"Flight Search Results - {len(flight_list)} flights found\n")
                f_out.write("="*50 + "\n\n")
                
                for i, flight in enumerate(flight_list, 1):
                    duration = flight.get('duration', 'N/A').replace('PT', '').lower()
                    
                    # Console Output (captured by Tee)
                    print(f"      {i}. {flight.get('airline')} {flight.get('flight_number')}")
                    print(f"         Price: {flight.get('price')} {flight.get('currency')}")
                    print(f"         Duration: {duration}")
                    print(f"         Departure: {flight.get('departure')} -> Arrival: {flight.get('arrival')}")
                    
                    # Separate File Output
                    f_out.write(f"{i}. {flight.get('airline')} {flight.get('flight_number')}\n")
                    f_out.write(f"   Price: {flight.get('price')} {flight.get('currency')}\n")
                    f_out.write(f"   Duration: {duration}\n")
                    f_out.write(f"   Departure: {flight.get('departure')} -> Arrival: {flight.get('arrival')}\n")
                    
                    stops = flight.get('stops', 0)
                    print(f"         Stops: {stops}")
                    f_out.write(f"   Stops: {stops}\n")
                    
                    segments = flight.get('segments', [])
                    if segments:
                        print("         Itinerary:")
                        f_out.write("   Itinerary:\n")
                        for j, seg in enumerate(segments):
                            seg_dur = seg.get('duration', '').replace('PT', '').lower()
                            print(f"           - Flight {seg.get('carrier')}{seg.get('number')}: {seg.get('origin')} -> {seg.get('destination')} ({seg_dur})")
                            f_out.write(f"     - Flight {seg.get('carrier')}{seg.get('number')}: {seg.get('origin')} -> {seg.get('destination')} ({seg_dur})\n")
                            
                            # Calculate layover if not last segment
                            if j < len(segments) - 1:
                                try:
                                    arrival = seg.get('arrival')
                                    next_dep = segments[j+1].get('departure')
                                    print(f"             [Layover at {seg.get('destination')}]")
                                    f_out.write(f"       [Layover at {seg.get('destination')}]\n")
                                except:
                                    pass
                    print("")
                    f_out.write("\n")
            
            print("      (ℹ️  Results also saved to flight_results.txt)")
        
        if flight_analysis:
            formatted_analysis = format_ai_analysis(flight_analysis)
            print(f"\n   🤖 AI Analysis:\n   {formatted_analysis.replace(chr(10), chr(10)+'   ')}")

        selected_flight = None
        if flight_list:
            # Interactive Flight Selection
            choice = get_user_selection(f"\n   👉 Select a flight (1-{len(flight_list)}): ", len(flight_list))
            selected_flight = flight_list[choice - 1]
            print(f"   ✅ Selected Flight: {selected_flight.get('airline')} {selected_flight.get('flight_number')}")

        # --- Hotel Selection ---
        hotels = session_data['results']['hotels']
        
        # Extract analysis if available
        hotel_analysis = ""
        if isinstance(hotels, dict):
            hotel_analysis = hotels.get('analysis', '')
            if 'results' in hotels:
                hotel_list = hotels.get('results', [])
            else:
                hotel_list = []
        elif isinstance(hotels, list):
            hotel_list = hotels
        else:
            hotel_list = []

        print(f"\n   🏨 Hotels found: {len(hotel_list)}")
        
        if hotel_list:
             print("\n      Detailed Hotel Options:")
             
             with open("hotel_results.txt", "w", encoding="utf-8") as h_out:
                h_out.write(f"Hotel Search Results - {len(hotel_list)} hotels found\n")
                h_out.write("="*50 + "\n\n")
                
                for i, hotel in enumerate(hotel_list, 1):
                    print(f"      {i}. {hotel.get('name')}")
                    print(f"         Rating: {hotel.get('rating', 'N/A')} stars")
                    print(f"         Price: {hotel.get('price_per_night')} / night")
                    print(f"         Address: {hotel.get('address', 'Address not available')}")
                    
                    h_out.write(f"{i}. {hotel.get('name')}\n")
                    h_out.write(f"   Rating: {hotel.get('rating', 'N/A')} stars\n")
                    h_out.write(f"   Price: {hotel.get('price_per_night')} / night\n")
                    h_out.write(f"   Address: {hotel.get('address', 'Address not available')}\n")
                    
                    amenities = hotel.get('amenities', [])
                    if amenities:
                        print(f"         Amenities: {', '.join(amenities)}")
                        h_out.write(f"   Amenities: {', '.join(amenities)}\n")
                    
                    print("")
                    h_out.write("\n")
             
             print("      (ℹ️  Results also saved to hotel_results.txt)")
        
        if hotel_analysis:
            formatted_analysis = format_ai_analysis(hotel_analysis)
            print(f"\n   🤖 AI Analysis:\n   {formatted_analysis.replace(chr(10), chr(10)+'   ')}")
            
        selected_hotel = None
        if hotel_list:
             # Interactive Hotel Selection
             choice = get_user_selection(f"\n   👉 Select a hotel (1-{len(hotel_list)}): ", len(hotel_list))
             selected_hotel = hotel_list[choice - 1]
             print(f"   ✅ Selected Hotel: {selected_hotel.get('name')}")

        # Update session with user selections
        orchestrator.update_session_selection(session_id, selected_flight, selected_hotel)

        # Step 3: Simulate human approval
        print("\n" + "="*50)
        print("3️⃣  Booking Summary")
        print("="*50)
        if selected_flight:
            print(f"✈️  Flight: {selected_flight.get('airline')} {selected_flight.get('flight_number')}")
            print(f"    Price: {selected_flight.get('price')} {selected_flight.get('currency')}")
        if selected_hotel:
            print(f"🏨  Hotel: {selected_hotel.get('name')}")
            print(f"    Price: {selected_hotel.get('price_per_night')} / night")
        print("-" * 50)
        
        while True:
            print("\nDo you want to confirm and book this itinerary? (y/n) ", end="")
            sys.stdout.flush()
            user_input = input().strip()
            
            # Manually log input
            if tee_logger:
                tee_logger.log.write(f"{user_input}\n")
                tee_logger.log.flush()
            
            if user_input.lower().endswith('y') or user_input.lower() == 'yes':
                user_input = 'y'
                break
            elif user_input.lower().endswith('n') or user_input.lower() == 'no':
                user_input = 'n'
                break
            else:
                print("   Please type 'y' for yes or 'n' for no.")
        
        if user_input == 'y':
            print("   Granting approval...")
            approval = orchestrator.grant_approval(session_id)
            print(f"   ✅ Booking confirmed!")
            print(f"   🎫 Confirmation: {approval['confirmation']['confirmation_code']}")
            
            # Step 4: View final session state
            print("\n4️⃣ Final session state:")
            session = orchestrator.session_service.get_session(session_id)
            
            # Clean up display of confirmation
            confirmation_display = approval["confirmation"]
            
            print(json.dumps({
                "state": session["state"],
                "confirmation": confirmation_display
            }, indent=2))
        else:
            print("   ❌ Booking cancelled by user.")

        print("\n✨ Demo complete! Check orchestrator.log for detailed agent activity.")
        
    finally:
        # Restore stdout and close file
        sys.stdout = original_stdout
        if tee_logger:
            tee_logger.close()

if __name__ == "__main__":
    asyncio.run(main())
