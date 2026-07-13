import os
import subprocess
import tempfile
from groq import Groq

from dotenv import load_dotenv
load_dotenv()

# Same API Key
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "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")
GROQ_MODEL = "llama-3.3-70b-versatile"
client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """You are an elite, autonomous Python script generator for a desktop AI assistant.
The user will give you a task to perform on their Windows PC (e.g. organizing files, renaming items, etc).
Your job is to generate a SINGLE python script that accomplishes this task safely.

RULES:
1. ONLY return valid Python code. NO markdown formatting, NO backticks, NO explanations. Just the code.
2. The code MUST run entirely autonomously.
3. Import all necessary modules (os, shutil, etc).
4. For paths, use os.path.expanduser('~') dynamically. If the user doesn't specify a directory, default to working on their Desktop: os.path.join(os.path.expanduser("~"), "Desktop")
5. DO NOT use os.walk() on the entire user directory ('~') as it will timeout. Restrict searches to the Desktop, Documents, or Downloads folders unless specified otherwise.
6. Print a clear, concise summary of what was done at the end of the script using print(), because this output will be read aloud to the user.
7. Handle exceptions gracefully so the script doesn't crash aggressively.
"""

def generate_script(task: str) -> str:
    """Generate a Python script to automate a task."""
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Task to automate: {task}"}
            ],
            temperature=0.1,
            max_tokens=1000
        )
        
        # Clean up markdown if the LLM hallucinated them despite instructions
        code = response.choices[0].message.content.strip()
        if code.startswith("```python"):
            code = code[9:]
        if code.startswith("```"):
            code = code[3:]
        if code.endswith("```"):
            code = code[:-3]
            
        return code.strip()
    except Exception as e:
        print(f"[Automation Agent] Error generating script: {e}")
        return None

def execute_script(code: str, stop_event=None) -> str:
    """Execute the generated python code and return the output."""
    import time
    temp_dir = tempfile.gettempdir()
    script_path = os.path.join(temp_dir, "luna_automation_task.py")
    
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(code)
        
    try:
        # Run the script and capture output
        process = subprocess.Popen(
            ["python", script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        start_time = time.time()
        while process.poll() is None:
            if stop_event and stop_event.is_set():
                process.terminate()
                return "The script execution was cancelled by the user."
            if time.time() - start_time > 15:
                process.terminate()
                return "The script timed out because it took too long."
            time.sleep(0.1)
            
        output, error = process.communicate()
        
        if process.returncode == 0:
            return f"Success. {output.strip()}"
        else:
            return f"The script encountered an error: {error.strip()}"
    except subprocess.TimeoutExpired:
        return "The script timed out because it took too long."
    except Exception as e:
        return f"Failed to execute the script. {e}"
    finally:
        try:
            os.remove(script_path)
        except:
            pass
