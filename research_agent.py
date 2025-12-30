import os
import re
import datetime
from mock_serper_search import mock_serper_search
from dotenv import load_dotenv
import requests
import json

# Load environment variables from .env file
load_dotenv()

# --- Tool Definitions ---

def serper_search(query: str) -> list:
    """Performs a web search using the Serper.dev API."""
    serper_api_key = os.getenv("SERPER_API_KEY")
    if not serper_api_key:
        raise ValueError("SERPER_API_KEY environment variable not set.")

    url = "https://google.serper.dev/search"
    headers = {'X-API-KEY': serper_api_key, 'Content-Type': 'application/json'}
    payload = {"q": query}

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        search_data = response.json()

        # Format results for consistency
        formatted_results = []
        if 'organic' in search_data:
            for result in search_data['organic']:
                formatted_results.append({
                    "title": result.get('title', 'No Title'),
                    "url": result.get('link', '#'),
                    "snippet": result.get('snippet', 'No snippet available.')
                })
        return formatted_results
    except requests.exceptions.RequestException as e:
        print(f"Error calling Serper API: {e}")
        return []

# --- LLM Interaction ---

def get_llm_response(prompt: str, temperature: float = 0.7, model: str = "gemma:2b"):
    """Gets a response from a local LLM using Ollama."""
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
    headers = {'Content-Type': 'application/json'}
    payload = {
        "model": model,
        "prompt": prompt,
        "options": {"temperature": temperature, "seed": 42},
        "stream": False # Important for ReAct parsing
    }
    try:
        response = requests.post(ollama_url, headers=headers, json=payload)
        response.raise_for_status()
        # Since stream=False, we can parse the JSON response directly
        response_json = response.json()
        return response_json.get('response', '')
    except requests.exceptions.RequestException as e:
        print(f"Error calling Ollama API: {e}")
        return None
    except json.JSONDecodeError:
        print(f"JSONDecodeError: Could not decode response: {response.text}")
        return None


# --- ReAct Agent Implementation ---

class ReActAgent:
    """
    A class to implement a ReAct (Reason + Act) agent.
    """
    def __init__(self, model: str, max_iterations: int = 10, temperature: float = 0.7):
        self.model = model
        self.max_iterations = max_iterations
        self.temperature = temperature
        self.history = []
        self._tools = {
            "search": serper_search,
            "finish": self._finish
        }
        self.final_answer = None

    def _finish(self, answer: str) -> str:
        """
        A tool to signify the end of the run and provide the final answer.
        """
        self.final_answer = answer
        return f"Final Answer: {answer}"

    def _build_prompt(self, query: str) -> str:
        """Constructs the prompt for the LLM, including the ReAct instructions and history."""
        # This prompt is based on the plan.md
        prompt = f"""You are a research assistant. Your goal is to answer the user's query by breaking it down and using the available tools.

You will work in a loop of Thought, Action, and Observation.

At each step, you must output a "Thought" explaining your reasoning.
Then, you must output an "Action" from the available tools.

Available tools:
- search[query]: Searches the web for the given query. Use it to find information.
- finish[answer]: Provides the final, comprehensive answer to the user.

Example:
User Query: What is the capital of France?

Thought: I need to find the capital of France. I will use the search tool.
Action: search[capital of France]

You will be given the "Observation" from your action.

Observation: [Search results for "capital of France" will be injected here]

Thought: The search results confirm that Paris is the capital. I have enough information to answer the user's query.
Action: finish[The capital of France is Paris.]

---
Begin!

User Query: {query}
"""
        # Add history to the prompt
        for thought, action, observation in self.history:
            prompt += f"\nThought: {thought}\nAction: {action}\nObservation: {observation}"

        return prompt

    def _parse_output(self, llm_output: str) -> tuple[str, str, str] | tuple[None, None, None]:
        """
        Parses the LLM's output to extract Thought and Action.
        Uses safe regex parsing, avoiding eval().
        """
        thought_matches = re.findall(r"Thought:\s*(.*)", llm_output, re.DOTALL)
        action_matches = re.findall(r"Action:\s*(\w+)\[(.*?)\]", llm_output, re.DOTALL)

        thought = thought_matches[-1].strip() if thought_matches else None
        
        tool_name = None
        tool_arg = None
        if action_matches:
            tool_name = action_matches[-1][0].strip()
            tool_arg = action_matches[-1][1].strip()

        if not thought:
            print("Warning: Could not parse Thought from LLM output.")
            return None, None, None
        
        if not tool_name:
            print("Warning: Could not parse Action from LLM output.")
            return None, None, None

        if tool_name not in self._tools:
            print(f"Error: LLM tried to use an unknown tool: {tool_name}")
            return thought, None, None # Return thought but no action

        return thought, tool_name, tool_arg

    def run(self, query: str) -> str:
        """
        Runs the ReAct loop to answer the user's query.
        """
        self.history = [] # Reset history for each run

        # Create a directory for this run's logs
        run_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        log_dir = f"logs/run_{run_id}"
        os.makedirs(log_dir, exist_ok=True)

        for i in range(self.max_iterations):
            print(f"--- Iteration {i+1} ---")

            # 1. Reason (and build prompt)
            prompt = self._build_prompt(query)

            with open(os.path.join(log_dir, f"llm_prompt_{i+1}.log"), "w") as f:
                f.write(prompt)

            # 2. Get LLM response
            llm_response = get_llm_response(prompt, temperature=self.temperature, model=self.model)

            print('---------' + str('finish' in llm_response) + '---------')
            if not llm_response:
                return "Error: Did not receive a response from the LLM."

            with open(os.path.join(log_dir, f"llm_response_{i+1}.log"), "w") as f:
                f.write(llm_response)

            # 3. Parse Thought and Action
            thought, tool_name, tool_arg = self._parse_output(llm_response)

            if thought:
                print(f"Thought: {thought}")
            if tool_name and tool_arg is not None:
                print(f"Action: {tool_name}[{tool_arg}]")

            if not tool_name:
                observation = "Invalid action. Please try again with a valid tool from the list."
            else:
                # 4. Act (Execute the tool)
                try:
                    tool_function = self._tools[tool_name]
                    observation = tool_function(tool_arg)
                    print(f"Observation: {str(observation)[:500]}...") # Print truncated observation
                except Exception as e:
                    observation = f"Error executing tool {tool_name}: {e}"
                    print(f"Error: {observation}")

            # 5. Check for finish condition
            if self.final_answer:
                print("--- Run Finished ---")
                return self.final_answer

            # 6. Record the cycle
            self.history.append((thought, f"{tool_name}[{tool_arg}]", observation))
            with open(os.path.join(log_dir, f"history_{i+1}.log"), "w") as f:
                json.dump(self.history, f, indent=4)

        print("--- Run Failed: Max iterations reached ---")
        return "The agent could not reach a conclusion within the iteration limit."


# --- Main Execution Block ---

def run_research_agent():
    """
    Main function to instantiate and run the ReAct research agent.
    """
    print("Welcome to the ReAct Deep Research Agent!")
    print("Please ensure your SERPER_API_KEY and OLLAMA_URL (optional) are set in the .env file.")

    # query = input("Please enter your research query: ")
    query = "What was the hottest day in 2024 in india and how much was the Sensex on that day?" # hardcoded for now

    # Initialize and run the agent
    agent = ReActAgent(model="gemma3:1b", max_iterations=5, temperature=0.5)
    final_answer = agent.run(query)

    print("\n--- Research Report ---")
    print(f"Query: {query}")
    print("\nFinal Answer:")
    print(final_answer)
    print("-----------------------")


if __name__ == "__main__":
    run_research_agent()
