"""
Configuration for Travel Orchestrator
Set USE_REAL_APIS = True when you get API keys
"""
import os
from dotenv import load_dotenv

load_dotenv()

# API Configuration
USE_REAL_APIS = True  # Set to True to use real APIs

# LLM Configuration - Google Gemini API
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
if not GOOGLE_API_KEY:
    print("⚠️  Warning: GOOGLE_API_KEY not found in environment variables.")
    print("   Set it in your .env file or environment to use real Gemini API calls.")

# Amadeus API (Flight Search)
AMADEUS_CLIENT_ID = os.getenv("AMADEUS_CLIENT_ID", "")
AMADEUS_CLIENT_SECRET = os.getenv("AMADEUS_CLIENT_SECRET", "")
if USE_REAL_APIS and (not AMADEUS_CLIENT_ID or not AMADEUS_CLIENT_SECRET):
    print("⚠️  Warning: Amadeus credentials not found but USE_REAL_APIS is True.")

# Mock API Settings (for demonstration)
MOCK_RESPONSE_DELAY = 0.5  # Simulate network latency (seconds)

# Observability
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR

# Application Default
DEFAULT_CURRENCY = "CAD"  # Default currency for flight and hotel search
