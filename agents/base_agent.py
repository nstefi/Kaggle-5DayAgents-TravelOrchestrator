"""
Base Agent class with LLM integration and observability
All travel agents inherit from this
"""
import os
import structlog
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import json

# Try to import Google GenAI components
try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    print("⚠️  Warning: google-generativeai not installed. Install with: pip install google-generativeai")

# Try to import Google ADK components for search tool
try:
    from google.adk.tools import google_search
    SEARCH_AVAILABLE = True
except ImportError:
    SEARCH_AVAILABLE = False

from config import GOOGLE_API_KEY

logger = structlog.get_logger()

class BaseAgent(ABC):
    """Abstract base for all travel agents"""
    
    def __init__(self, name: str, role: str, use_search: bool = False):
        self.name = name
        self.role = role
        self.use_search = use_search
        self.logger = logger.bind(agent=name)
        
        # Initialize Gemini model if API key is available
        self.gemini_model = None
        self.search_tool = None
        
        if GENAI_AVAILABLE and GOOGLE_API_KEY:
            try:
                # Configure Gemini API
                genai.configure(api_key=GOOGLE_API_KEY)
                
                # Initialize Gemini model
                self.gemini_model = genai.GenerativeModel('gemini-2.5-flash-lite')
                
                # Add google_search tool if enabled and available
                if use_search and SEARCH_AVAILABLE:
                    self.search_tool = google_search
                
                self.logger.info("agent_initialized", role=role, gemini_enabled=True, search_enabled=use_search and SEARCH_AVAILABLE)
            except Exception as e:
                self.logger.warning("gemini_init_failed", error=str(e))
                self.gemini_model = None
        else:
            if not GENAI_AVAILABLE:
                self.logger.warning("agent_initialized", role=role, gemini_enabled=False, reason="google-generativeai not available")
            elif not GOOGLE_API_KEY:
                self.logger.warning("agent_initialized", role=role, gemini_enabled=False, reason="API key not set")
    
    @abstractmethod
    async def execute(self, query: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        """Execute agent's primary task"""
        pass
    
    async def analyze_with_llm(self, prompt: str, data: Any) -> str:
        """Use Gemini LLM to analyze results"""
        self.logger.debug("llm_analysis", prompt_length=len(prompt))
        
        # If Gemini is not available, return mock response
        if not self.gemini_model:
            return f"Agent {self.name} analyzed {len(str(data))} characters of data (mock mode - set GOOGLE_API_KEY to enable Gemini)"
        
        try:
            # Format the data for analysis
            data_str = json.dumps(data, indent=2) if isinstance(data, (dict, list)) else str(data)
            
            # Create a comprehensive prompt
            full_prompt = f"""{prompt}

Data to analyze:
{data_str}

Please provide a concise analysis and recommendation based on this data."""
            
            # Call Gemini API (synchronous call wrapped in async)
            import asyncio
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.gemini_model.generate_content(full_prompt)
            )
            
            if response and hasattr(response, 'text'):
                analysis = response.text
                self.logger.info("llm_analysis_complete", agent=self.name, response_length=len(analysis))
                return analysis
            else:
                self.logger.warning("llm_analysis_empty_response", agent=self.name)
                return f"Analysis completed but no detailed response available."
                
        except Exception as e:
            self.logger.error("llm_analysis_error", agent=self.name, error=str(e))
            return f"Analysis error: {str(e)}"
    
    async def search_internet(self, query: str) -> Dict[str, Any]:
        """Search the internet using Google Search tool"""
        if not self.search_tool:
            return {
                "status": "error",
                "error_message": "Internet search not enabled for this agent. Install google-adk to enable search."
            }
        
        try:
            self.logger.info("internet_search_start", agent=self.name, query=query)
            # Note: google_search from ADK is designed to be used within an ADK Agent context
            # For our use case, we'll create a simple wrapper or use it differently
            # This is a placeholder - in production, you'd integrate this properly
            return {
                "status": "success",
                "message": f"Search capability available for: {query}",
                "note": "Internet search tool is available. To use it fully, integrate with ADK Agent framework."
            }
        except Exception as e:
            self.logger.error("internet_search_error", agent=self.name, error=str(e))
            return {
                "status": "error",
                "error_message": str(e)
            }
    
    def log_metrics(self, metric_name: str, value: float, tags: Dict[str, str] = None):
        """Log performance metrics"""
        self.logger.info("agent_metric", metric=metric_name, value=value, tags=tags or {})