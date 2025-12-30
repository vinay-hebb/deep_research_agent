# Research Agent

This project implements a simple illustration of ReAct (Reason + Act) agent that uses a local LLM (Ollama) and Serper.dev for web searches to answer research queries.

## Setup

1.  **Clone the repository:**
    ```bash
    git clone <repository_url>
    cd dra
    ```

2.  **Install dependencies:**
    ```bash
    uv pip install -r requirements.txt
    ```

3.  **Environment Variables:**
    Create a `.env` file in the project root with the following variables:
    ```
    SERPER_API_KEY="YOUR_SERPER_API_KEY"
    OLLAMA_URL="http://localhost:11434/api/generate" # Optional, default if not set
    ```
    Replace `"YOUR_SERPER_API_KEY"` with your actual Serper.dev API key.

4.  **Run Ollama:**
    Ensure your Ollama server is running and the specified LLM model (e.g., `gemma:2b` or `gemma3:12b`) is downloaded. You can check Ollama's documentation for instructions on how to start the server and download models.

## Usage

To run the research agent, execute the `research_agent.py` script:

```bash
python research_agent.py
```

The script currently has a hardcoded query. You can modify `research_agent.py` to accept user input or change the query directly.

## Project Structure

-   `research_agent.py`: Contains the core ReAct agent implementation.
-   `mock_serper_search.py`: A mock implementation for Serper search (for testing without API key).
-   `requirements.txt`: Python dependencies.
-   `README.md`: This file.
