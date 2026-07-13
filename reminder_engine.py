import json
import os
import time
import threading
import sys
from datetime import datetime, timedelta

def get_config_path(filename):
    if sys.platform == "win32":
        appdata = os.getenv('APPDATA')
        if appdata:
            user_dir = os.path.join(appdata, "luna-desktop")
        else:
            user_dir = os.path.expanduser("~/.luna-desktop")
    else:
        user_dir = os.path.expanduser("~/.luna-desktop")
    os.makedirs(user_dir, exist_ok=True)
    return os.path.join(user_dir, filename)

REMINDERS_FILE = get_config_path("reminders.json")

def load_reminders() -> list:
    if not os.path.exists(REMINDERS_FILE):
        return []
    try:
        with open(REMINDERS_FILE, 'r') as f:
            return json.load(f)
    except Exception:
        return []

def save_reminders(reminders):
    with open(REMINDERS_FILE, 'w') as f:
        json.dump(reminders, f)

def add_reminder(task: str, time_value: float, time_unit: str = "minutes") -> str:
    reminders = load_reminders()
    
    time_unit = time_unit.lower().strip()
    if "second" in time_unit:
        delta = timedelta(seconds=time_value)
        unit_str = "second" if time_value == 1 else "seconds"
    elif "hour" in time_unit:
        delta = timedelta(hours=time_value)
        unit_str = "hour" if time_value == 1 else "hours"
    else: # default to minutes
        delta = timedelta(minutes=time_value)
        unit_str = "minute" if time_value == 1 else "minutes"
        
    trigger_time = (datetime.now() + delta).timestamp()
    reminders.append({"task": task, "trigger_time": trigger_time})
    save_reminders(reminders)
    
    # Format number nicely (e.g. 5 instead of 5.0)
    formatted_val = int(time_value) if time_value == int(time_value) else time_value
    return f"I will remind you to {task} in {formatted_val} {unit_str}."

def list_reminders() -> str:
    reminders = load_reminders()
    if not reminders:
        return "You have no upcoming reminders."
    
    now = datetime.now().timestamp()
    valid = [r for r in reminders if r["trigger_time"] > now]
    if not valid:
        return "You have no upcoming reminders."
        
    return f"You have {len(valid)} reminders pending."

def cancel_reminder(task: str) -> str:
    reminders = load_reminders()
    initial_count = len(reminders)
    task_lower = task.lower()
    
    # Filter out anything matching the string
    reminders = [r for r in reminders if task_lower not in r["task"].lower()]
    
    if len(reminders) == initial_count:
        return f"I couldn't find a reminder matching {task}."
    
    save_reminders(reminders)
    return f"I have cancelled the reminder for {task}."

def handle_reminder(action: str, task: str = "", time_value: float = 0, time_unit: str = "minutes") -> str:
    action = action.lower()
    if action in ("add", "set"):
        return add_reminder(task, time_value, time_unit)
    if action in ("list", "show"):
        return list_reminders()
    if action in ("cancel", "delete"):
        return cancel_reminder(task)
    return "I'm not sure what you want to do with reminders."

def start_reminder_daemon(speak_func):
    def loop():
        while True:
            reminders = load_reminders()
            now = datetime.now().timestamp()
            pending = []
            triggered = False
            
            for r in reminders:
                if now >= r["trigger_time"]:
                    speak_func(f"Reminder: It is time to {r['task']}.")
                    triggered = True
                else:
                    pending.append(r)
            
            if triggered:
                save_reminders(pending)
                
            time.sleep(1)  # Check every second for exact timer triggers
            
    t = threading.Thread(target=loop, daemon=True)
    t.start()
