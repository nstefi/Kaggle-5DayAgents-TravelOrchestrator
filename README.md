# Travel Orchestrator - Multi-Agent System

A sophisticated travel booking system powered by parallel and sequential agents with human approval workflows.

## 🚀 Quick Start

### 1. Setup Virtual Environment (PyCharm)
```bash
# In PyCharm Terminal:
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configuration
This project uses environment variables for API keys.
1. Rename the file `.env_template` to `.env`
2. Open `.env` and add your API keys:
   ```
   GOOGLE_API_KEY=your_gemini_api_key_here
   AMADEUS_CLIENT_ID=your_amadeus_api_key_here
   AMADEUS_CLIENT_SECRET=your_amadeus_api_secret_here
   ```
   
   *   **Google Gemini API**: [Get key here](https://aistudio.google.com/app/apikey)
   *   **Amadeus API**: [Get keys here](https://developers.amadeus.com/) (Create a new app in My Self-Service Workspace)
