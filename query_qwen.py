import json
import urllib.request
import urllib.error
from typing import Any, Dict, Optional

def query_qwen(
    prompt: str,
    system_prompt: Optional[str] = None,
    model: str = "tinyllama:latest",
    host: str = "http://localhost:11434",
    options: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Queries the local Ollama instance running the Qwen 3.5 9b model.

    Args:
        prompt (str): The user prompt to send to the model.
        system_prompt (str, optional): Optional system instructions to guide model behavior.
        model (str): The model name (defaults to 'qwen3.5:9b').
        host (str): The base URL of the local Ollama service.
        options (dict, optional): Additional parameters for model generation (e.g. temperature).

    Returns:
        str: The generated text response.

    Raises:
        ConnectionError: If the Ollama server is not running or unreachable.
        RuntimeError: If Ollama fails to process the request or returns an error.
    """
    url = f"{host.rstrip('/')}/api/generate"
    
    payload: Dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False
    }
    
    if system_prompt:
        payload["system"] = system_prompt
        
    if options:
        payload["options"] = options
        
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            if response.status != 200:
                raise RuntimeError(f"Ollama returned HTTP status {response.status}")
            
            response_data = json.loads(response.read().decode("utf-8"))
            return response_data.get("response", "")
            
    except urllib.error.URLError as e:
        raise ConnectionError(
            f"Could not connect to Ollama at {host}. Please make sure Ollama is running. Error: {e}"
        ) from e
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse JSON response from Ollama: {e}") from e

if __name__ == "__main__":
    # Example usage for testing the query function
    print("Testing connection to Qwen 3.5 9b via Ollama...")
    try:
        response = query_qwen(
            prompt="Hello! Briefly introduce yourself in one sentence.",
            system_prompt="You are a helpful coding assistant."
        )
        print("\nResponse:")
        print(response)
    except Exception as e:
        print(f"\nError: {e}")
