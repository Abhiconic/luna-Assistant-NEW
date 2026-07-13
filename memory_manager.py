import os
import json

MEMORY_DIR = os.path.join(os.path.expanduser("~"), "Luna_Memory")
FACTS_FILE = os.path.join(MEMORY_DIR, "user_facts.json")
CHAT_FILE = os.path.join(MEMORY_DIR, "chat_history.json")

def _ensure_dir():
    if not os.path.exists(MEMORY_DIR):
        os.makedirs(MEMORY_DIR, exist_ok=True)

def load_facts() -> list:
    """Load long-term memory facts about the user."""
    _ensure_dir()
    if not os.path.exists(FACTS_FILE):
        return []
    try:
        with open(FACTS_FILE, 'r') as f:
            return json.load(f)
    except Exception:
        return []

def save_fact(fact: str):
    """Save a new fact to long-term memory."""
    facts = load_facts()
    if fact not in facts:
        facts.append(fact)
        with open(FACTS_FILE, 'w') as f:
            json.dump(facts, f, indent=4)

def load_chat_history() -> list:
    """Load short-term chat history."""
    _ensure_dir()
    if not os.path.exists(CHAT_FILE):
        return []
    try:
        with open(CHAT_FILE, 'r') as f:
            return json.load(f)
    except Exception:
        return []

def save_chat_history(history: list):
    """Save short-term chat history."""
    _ensure_dir()
    try:
        with open(CHAT_FILE, 'w') as f:
            json.dump(history, f, indent=4)
    except Exception as e:
        print(f"[Memory] Failed to save chat history: {e}")

def get_relational_facts_prompt() -> str:
    """Compiles all known facts about the user into a clean system-prompt guide."""
    facts = load_facts()
    if not facts:
        return ""
    prompt_lines = [
        "\nIMPORTANT USER CONTEXT (USE THIS TO BE EMРАTHETIC, WARM AND CONTEXT-AWARE):",
        "Here are verified facts about the user that you must remember:"
    ]
    for fact in facts:
        prompt_lines.append(f" - {fact}")
    prompt_lines.append("Reference these facts naturally in conversation when relevant, but do not sound robotic.")
    return "\n".join(prompt_lines)

def extract_relational_facts(text: str) -> bool:
    """
    Lightweight, fast, offline regular expression fact extractor.
    Extracts high-value user preferences directly to JSON to avoid LLM lag.
    """
    import re
    text_lower = text.lower().strip()
    
    # Define regex pattern mappings
    patterns = [
        (r"\bmy name is ([\w\s]{2,20})\b", "User's name is {0}"),
        (r"\bi am working on ([\w\s.-]{2,30})\b", "User is working on {0}"),
        (r"\bmy favorite ([\w\s]{2,15}) is ([\w\s]{2,20})\b", "User's favorite {0} is {1}"),
        (r"\bi live in ([\w\s]{2,20})\b", "User lives in {0}"),
        (r"\bi love ([\w\s]{2,20})\b", "User loves {0}"),
        (r"\bmy project is ([\w\s.-]{2,30})\b", "User's current project is {0}")
    ]
    
    fact_added = False
    for regex, template in patterns:
        match = re.search(regex, text_lower)
        if match:
            groups = [g.strip().title() for g in match.groups()]
            fact = template.format(*groups)
            save_fact(fact)
            fact_added = True
            print(f"[Memory Engine] Saved new relational fact: {fact}")
            
    return fact_added

