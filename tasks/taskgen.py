import sys
import os
import argparse
import re
import random
import urllib.request
import urllib.parse

# Add project root to path so we can import query_qwen
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from query_qwen import query_qwen

# Fallback templates catalog to ensure we always have a high-quality coding challenge
# if the internet search fails or if using tinyllama.
TEMPLATES = {
    "palindrome": {
        "title": "Check Palindrome",
        "description": "Write a function that checks if a string is a palindrome. It should ignore casing and non-alphanumeric characters.",
        "difficulty": "Easy",
        "correct_code": "def is_palindrome(s):\n    cleaned = ''.join(c.lower() for c in s if c.isalnum())\n    return cleaned == cleaned[::-1]",
        "buggy_code": "def is_palindrome(s):\n    cleaned = ''.join(c.lower() for c in s if c.isalnum())\n    # BUG: comparing cleaned to a substring missing the last character\n    return cleaned == cleaned[:-1][::-1]",
        "starter_code": "def is_palindrome(s):\n    \"\"\"\n    Check if a string is a palindrome.\n    Ignore casing and non-alphanumeric characters.\n    \"\"\"\n    pass",
        "test_cases": [
            {"input": "'A man, a plan, a canal: Panama'", "expected": "True"},
            {"input": "'hello'", "expected": "False"}
        ],
        "hidden_edge_cases": [
            {"input": "''", "expected": "True"},
            {"input": "'a'", "expected": "True"}
        ]
    },
    "fizzbuzz": {
        "title": "FizzBuzz",
        "description": "Write a function that returns a list of strings representing numbers from 1 to n. For multiples of 3 return 'Fizz', for multiples of 5 return 'Buzz', for both return 'FizzBuzz', else return the number as a string.",
        "difficulty": "Easy",
        "correct_code": "def fizzbuzz(n):\n    result = []\n    for i in range(1, n + 1):\n        if i % 3 == 0 and i % 5 == 0:\n            result.append('FizzBuzz')\n        elif i % 3 == 0:\n            result.append('Fizz')\n        elif i % 5 == 0:\n            result.append('Buzz')\n        else:\n            result.append(str(i))\n    return result",
        "buggy_code": "def fizzbuzz(n):\n    result = []\n    for i in range(1, n + 1):\n        # BUG: checking individual factors first makes FizzBuzz block unreachable\n        if i % 3 == 0:\n            result.append('Fizz')\n        elif i % 5 == 0:\n            result.append('Buzz')\n        elif i % 3 == 0 and i % 5 == 0:\n            result.append('FizzBuzz')\n        else:\n            result.append(str(i))\n    return result",
        "starter_code": "def fizzbuzz(n):\n    \"\"\"\n    Return a list of strings representing numbers from 1 to n.\n    Multiples of 3 -> 'Fizz'\n    Multiples of 5 -> 'Buzz'\n    Multiples of both -> 'FizzBuzz'\n    Others -> number as a string\n    \"\"\"\n    pass",
        "test_cases": [
            {"input": "3", "expected": "['1', '2', 'Fizz']"},
            {"input": "15", "expected": "['1', '2', 'Fizz', '4', 'Buzz', 'Fizz', '7', '8', 'Fizz', 'Buzz', '11', 'Fizz', '13', '14', 'FizzBuzz']"}
        ],
        "hidden_edge_cases": [
            {"input": "1", "expected": "['1']"},
            {"input": "0", "expected": "[]"}
        ]
    },
    "factorial": {
        "title": "Factorial Calculation",
        "description": "Write a recursive function that calculates the factorial of a non-negative integer n. For n=0, return 1.",
        "difficulty": "Medium",
        "correct_code": "def factorial(n):\n    if n == 0 or n == 1:\n        return 1\n    return n * factorial(n - 1)",
        "buggy_code": "def factorial(n):\n    # BUG: base case returns 0 instead of 1, resulting in all factorials being 0\n    if n == 0 or n == 1:\n        return 0\n    return n * factorial(n - 1)",
        "starter_code": "def factorial(n):\n    \"\"\"\n    Calculate the factorial of a non-negative integer n recursively.\n    \"\"\"\n    pass",
        "test_cases": [
            {"input": "5", "expected": "120"},
            {"input": "3", "expected": "6"}
        ],
        "hidden_edge_cases": [
            {"input": "0", "expected": "1"},
            {"input": "1", "expected": "1"}
        ]
    },
    "count_vowels": {
        "title": "Count Vowels",
        "description": "Write a function that counts and returns the number of vowels (a, e, i, o, u) in a given string.",
        "difficulty": "Easy",
        "correct_code": "def count_vowels(s):\n    vowels = set('aeiouAEIOU')\n    return sum(1 for char in s if char in vowels)",
        "buggy_code": "def count_vowels(s):\n    vowels = 'aeiouAEIOU'\n    count = 0\n    for char in s:\n        # BUG: comparing character to the whole vowels string instead of checking membership\n        if char == vowels:\n            count += 1\n    return count",
        "starter_code": "def count_vowels(s):\n    \"\"\"\n    Count and return the number of vowels (a, e, i, o, u) in a string.\n    \"\"\"\n    pass",
        "test_cases": [
            {"input": "'hello'", "expected": "2"},
            {"input": "'Python'", "expected": "1"}
        ],
        "hidden_edge_cases": [
            {"input": "''", "expected": "0"},
            {"input": "'xyz'", "expected": "0"}
        ]
    },
    "find_max": {
        "title": "Find Maximum Value",
        "description": "Write a function that finds and returns the maximum value in a list of integers. Return None if the list is empty.",
        "difficulty": "Medium",
        "correct_code": "def find_max(arr):\n    if not arr:\n        return None\n    max_val = arr[0]\n    for val in arr:\n        if val > max_val:\n            max_val = val\n    return max_val",
        "buggy_code": "def find_max(arr):\n    if not arr:\n        return None\n    # BUG: initializing max_val to 0 fails when all values in arr are negative\n    max_val = 0\n    for val in arr:\n        if val > max_val:\n            max_val = val\n    return max_val",
        "starter_code": "def find_max(arr):\n    \"\"\"\n    Find and return the maximum value in a list of integers.\n    Return None if the list is empty.\n    \"\"\"\n    pass",
        "test_cases": [
            {"input": "[1, 5, 3, 9, 2]", "expected": "9"},
            {"input": "[-5, -2, -10]", "expected": "-2"}
        ],
        "hidden_edge_cases": [
            {"input": "[]", "expected": "None"},
            {"input": "[42]", "expected": "42"}
        ]
    }
}

def clean_html(text: str) -> str:
    return re.sub(r'<[^>]+>', '', text).strip()

def search_internet(topic: str) -> list:
    """
    Queries DuckDuckGo HTML search for coding challenges/research problems
    relating to the topic, returning titles, URLs, and text snippets.
    """
    # Target search queries for coding challenges / algorithms / research problems
    query = f"{topic} coding challenge OR research algorithm problem"
    url = 'https://html.duckduckgo.com/html/?' + urllib.parse.urlencode({'q': query})
    req = urllib.request.Request(
        url,
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    )
    try:
        print(f"[Search] Querying internet for: '{topic}'...", file=sys.stderr)
        with urllib.request.urlopen(req) as response:
            html = response.read().decode('utf-8')
            
            # Find all title links and snippets
            titles = re.findall(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.DOTALL)
            snippets = re.findall(r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>', html, re.DOTALL)
            
            count = min(len(titles), len(snippets))
            extracted = []
            for i in range(count):
                href, title_raw = titles[i]
                title = clean_html(title_raw)
                snippet = clean_html(snippets[i])
                
                # Decode uddg redirect URL
                target_url = href
                if 'uddg=' in href:
                    parsed = urllib.parse.urlparse(href)
                    query_params = urllib.parse.parse_qs(parsed.query)
                    if 'uddg' in query_params:
                        target_url = query_params['uddg'][0]
                
                extracted.append({
                    "title": title,
                    "url": target_url,
                    "snippet": snippet
                })
            
            print(f"[Search] Found {len(extracted)} search result references.", file=sys.stderr)
            return extracted
    except Exception as e:
        print(f"[Search] Warning: Search request failed ({e}).", file=sys.stderr)
        return []

def clean_json(text: str) -> str:
    match = re.search(r"```(?:json)?\n(.*?)\n```", text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()

def print_challenge_layout(title: str, difficulty: str, challenge_type: str, description: str, starter_code: str, test_cases: list, solution_code: str):
    # Print the challenge beautifully to stdout
    print("\n" + "=" * 70)
    print(f" CHALLENGE: {title}")
    print(f" DIFFICULTY: {difficulty.upper()}")
    print(f" TYPE: {challenge_type.upper()}")
    print("=" * 70)
    print(f"\nDESCRIPTION:\n{description}\n")
    print("-" * 70)
    print("STARTER CODE / CODE TO FIX:")
    print("-" * 70)
    print(starter_code)
    print("-" * 70)
    print("TEST CASES:")
    print("-" * 70)
    for idx, tc in enumerate(test_cases, 1):
        print(f"Test Case {idx}:")
        print(f"  Input   : {tc.get('input', '')}")
        print(f"  Expected: {tc.get('expected', '')}")
    print("=" * 70)
    
    # Save the solution to tasks/solution.txt
    solution_file = os.path.join(os.path.dirname(__file__), "solution.txt")
    with open(solution_file, "w", encoding="utf-8") as f:
        f.write(f"CHALLENGE SOLUTION: {title}\n")
        f.write(f"Difficulty: {difficulty}\n")
        f.write("=" * 50 + "\n\n")
        f.write("SOLUTION CODE:\n")
        f.write(solution_code)
        f.write("\n")
        
    print(f"\n[INFO] The correct solution has been written to: {solution_file}", file=sys.stderr)

def generate_challenge(topic: str, difficulty: str, model: str, rounds: int):
    # Determine type of challenge
    challenge_type = random.choice(["debugging", "implementation"])
    
    # ------------------------------------------------------------------
    # FALLBACK RULE: If model is tinyllama, skip search/generation
    # ------------------------------------------------------------------
    if "tinyllama" in model:
        print(f"[Fallback] tinyllama is too small to parse internet searches.", file=sys.stderr)
        
        # Match local template if possible
        selected_template = None
        template_key = topic.lower().strip()
        for key, value in TEMPLATES.items():
            if key in template_key or template_key in key:
                selected_template = value
                topic = key
                break
        
        if not selected_template:
            topic = random.choice(list(TEMPLATES.keys()))
            selected_template = TEMPLATES[topic]
            print(f"Notice: Topic '{template_key}' not in templates. Defaulting to: '{topic}'\n", file=sys.stderr)
            
        starter_code = selected_template["buggy_code"] if challenge_type == "debugging" else selected_template["starter_code"]
        print_challenge_layout(
            title=selected_template["title"],
            difficulty=selected_template["difficulty"] if difficulty == "random" else difficulty,
            challenge_type=challenge_type,
            description=selected_template["description"],
            starter_code=starter_code,
            test_cases=selected_template["test_cases"],
            solution_code=selected_template["correct_code"]
        )
        return

    # 1. Search the internet
    search_results = search_internet(topic)
    search_context = ""
    if search_results:
        for idx, res in enumerate(search_results[:5], 1):
            search_context += f"Result #{idx}:\nTitle: {res['title']}\nSnippet: {res['snippet']}\nURL: {res['url']}\n\n"
    else:
        print("[Warning] No internet search results found. Falling back to local templates...", file=sys.stderr)
        # Fallback template matching
        selected_template = None
        template_key = topic.lower().strip()
        for key, value in TEMPLATES.items():
            if key in template_key or template_key in key:
                selected_template = value
                break
        if not selected_template:
            selected_template = TEMPLATES[random.choice(list(TEMPLATES.keys()))]
        
        starter_code = selected_template["buggy_code"] if challenge_type == "debugging" else selected_template["starter_code"]
        print_challenge_layout(
            title=selected_template["title"],
            difficulty=selected_template["difficulty"] if difficulty == "random" else difficulty,
            challenge_type=challenge_type,
            description=selected_template["description"],
            starter_code=starter_code,
            test_cases=selected_template["test_cases"],
            solution_code=selected_template["correct_code"]
        )
        return

    # If using a larger model (qwen), run the generation and evaluation loop
    print("=" * 70, file=sys.stderr)
    print("                    GENERATING CODING CHALLENGE", file=sys.stderr)
    print("=" * 70, file=sys.stderr)
    print(f"Topic      : {topic}", file=sys.stderr)
    print(f"Difficulty : {difficulty}", file=sys.stderr)
    print(f"Model      : {model}", file=sys.stderr)
    print("=" * 70 + "\n", file=sys.stderr)
    
    print("[1/3] Querying LLM to synthesize challenge from search snippets...", file=sys.stderr)
    
    gen_prompt = (
        f"You are a master software engineering instructor.\n"
        f"Create a unique, high-quality programming challenge about: '{topic}'.\n"
        f"Difficulty: {difficulty}\n\n"
        f"Here are search results from the internet regarding this topic to use as reference and inspiration:\n"
        f"{search_context}\n\n"
        f"The challenge type is: {challenge_type}\n"
        f"- If type is 'debugging': provide buggy_code containing a subtle logic error (no syntax errors) that they must fix.\n"
        f"- If type is 'implementation': provide starter_code with a function definition, a clear docstring, and a pass statement.\n\n"
        f"You MUST return ONLY a valid JSON object matching the following schema structure:\n"
        f"{{\n"
        f"  \"title\": \"A concise, engaging title for the challenge\",\n"
        f"  \"difficulty\": \"{difficulty}\",\n"
        f"  \"type\": \"{challenge_type}\",\n"
        f"  \"description\": \"Detailed explanation of what the user needs to do, inputs, expected outputs, rules, constraints, and edge cases.\",\n"
        f"  \"starter_code\": \"The Python code block for the user.\",\n"
        f"  \"solution_code\": \"The correct, working Python code implementation.\",\n"
        f"  \"test_cases\": [\n"
        f"    {{\"input\": \"Sample input parameter description\", \"expected\": \"Expected return value\"}}\n"
        f"  ]\n"
        f"}}\n\n"
        f"Ensure all code inside the JSON uses escaped newlines (\\n) and double quotes properly. Output ONLY the JSON block."
    )
    
    try:
        initial_response = query_qwen(
            prompt=gen_prompt,
            system_prompt="You are an expert programming challenge generator that outputs only JSON.",
            model=model,
            options={"num_ctx": 4096}
        )
        current_response = initial_response
        
        # Self-critique & refine loop (Agentic Evaluation)
        for r in range(1, rounds + 1):
            print(f"[2/3] Round {r}/{rounds}: Critiquing challenge quality...", file=sys.stderr)
            eval_prompt = (
                f"You are a strict, detail-oriented programming reviewer.\n"
                f"Critique this generated challenge item:\n\n"
                f"--- CHALLENGE ITEM ---\n"
                f"{current_response}\n"
                f"----------------------\n\n"
                f"Evaluate based on:\n"
                f"1. Is it a valid JSON object matching the required schema?\n"
                f"2. Is the challenge actually challenging, complete, and suited for a {difficulty} level?\n"
                f"3. If type is 'debugging', does the buggy_code contain a real, non-syntax logic bug? If type is 'implementation', is the starter_code correct?\n"
                f"4. Is the problem logically consistent and actually solvable? Are the test cases correct?\n\n"
                f"Write a brief critique pointing out any flaws. If it is perfect, write 'Perfect'."
            )
            
            critique = query_qwen(
                prompt=eval_prompt,
                system_prompt="You are a strict code and lesson quality critic.",
                model=model,
                options={"num_ctx": 4096}
            )
            
            print(f"[3/3] Round {r}/{rounds}: Refining challenge based on critique...", file=sys.stderr)
            refine_prompt = (
                f"You are a master software engineering instructor.\n"
                f"Improve the challenge based on the critique.\n\n"
                f"--- PREVIOUS VERSION ---\n"
                f"{current_response}\n"
                f"------------------------\n\n"
                f"--- CRITIQUE ---\n"
                f"{critique}\n"
                f"----------------\n\n"
                f"Regenerate the challenge. Ensure you resolve all flaws. Return ONLY a single valid JSON block containing: title, difficulty, type, description, starter_code, solution_code, test_cases."
            )
            
            current_response = query_qwen(
                prompt=refine_prompt,
                system_prompt="You are a precise programming challenge generator that outputs only JSON.",
                model=model,
                options={"num_ctx": 4096}
            )
            
        cleaned = clean_json(current_response)
        import json
        data = json.loads(cleaned)
        
        print_challenge_layout(
            title=data.get('title', f"Challenge about {topic}"),
            difficulty=data.get('difficulty', difficulty),
            challenge_type=data.get('type', challenge_type),
            description=data.get('description', ''),
            starter_code=data.get('starter_code', ''),
            test_cases=data.get('test_cases', []),
            solution_code=data.get('solution_code', '')
        )
        
    except Exception as e:
        print(f"\n[Warning] LLM failed to generate valid challenge JSON ({e}). Falling back to local templates...", file=sys.stderr)
        # Fallback template matching
        selected_template = None
        template_key = topic.lower().strip()
        for key, value in TEMPLATES.items():
            if key in template_key or template_key in key:
                selected_template = value
                break
        if not selected_template:
            selected_template = TEMPLATES[random.choice(list(TEMPLATES.keys()))]
        
        starter_code = selected_template["buggy_code"] if challenge_type == "debugging" else selected_template["starter_code"]
        print_challenge_layout(
            title=selected_template["title"],
            difficulty=selected_template["difficulty"] if difficulty == "random" else difficulty,
            challenge_type=challenge_type,
            description=selected_template["description"],
            starter_code=starter_code,
            test_cases=selected_template["test_cases"],
            solution_code=selected_template["correct_code"]
        )

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a programming challenge on a topic.")
    parser.add_argument(
        "topic", 
        type=str, 
        nargs="?",
        default="palindrome",
        help="The topic for the challenge (e.g. palindrome, fizzbuzz, factorial, count_vowels, find_max)."
    )
    parser.add_argument(
        "--difficulty", 
        type=str, 
        choices=["Easy", "Medium", "Hard", "random"],
        default="random",
        help="Difficulty level."
    )
    parser.add_argument(
        "--model", 
        type=str, 
        default="qwen3.5:9b", 
        help="Ollama model to use."
    )
    parser.add_argument(
        "--rounds", 
        type=int, 
        default=1, 
        help="Number of refinement rounds."
    )
    args = parser.parse_args()
    
    diff = args.difficulty
    if diff == "random":
        diff = random.choice(["Easy", "Medium", "Hard"])
        
    generate_challenge(args.topic, diff, args.model, args.rounds)
