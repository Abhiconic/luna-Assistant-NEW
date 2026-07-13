import os
import json
import time

MEMORY_DIR = os.path.join(os.path.expanduser("~"), "Luna_Memory")
STATS_FILE = os.path.join(MEMORY_DIR, "user_game_stats.json")

def _ensure_dir():
    if not os.path.exists(MEMORY_DIR):
        os.makedirs(MEMORY_DIR, exist_ok=True)

def load_game_stats() -> dict:
    """Loads current level, XP, focus streak, and activity timing details."""
    _ensure_dir()
    default_stats = {
        "level": 1,
        "xp": 0,
        "streak": 0,
        "last_active": 0.0,
        "sessions_completed": 0
    }
    if not os.path.exists(STATS_FILE):
        return default_stats
    try:
        with open(STATS_FILE, 'r') as f:
            data = json.load(f)
            # Ensure all keys exist
            for k, v in default_stats.items():
                if k not in data:
                    data[k] = v
            return data
    except Exception:
        return default_stats

def save_game_stats(stats: dict):
    """Saves gamification state to disk."""
    _ensure_dir()
    try:
        with open(STATS_FILE, 'w') as f:
            json.dump(stats, f, indent=4)
    except Exception as e:
        print(f"[Gamification] Failed to save stats: {e}")

def award_xp(amount: int, activity_name: str) -> str:
    """
    Awards XP points to the user, tracking levels and streak multipliers.
    Returns a spoken notification string.
    """
    stats = load_game_stats()
    now = time.time()
    
    # Check streak multiplier (activity within 24 hours increases streak)
    day_in_seconds = 86400
    if stats["last_active"] > 0:
        elapsed = now - stats["last_active"]
        if elapsed < day_in_seconds:
            # Active within a day - maintain/bump streak
            if elapsed > 1800:  # Only increase streak if at least 30 mins elapsed (prevent spam)
                stats["streak"] = min(stats["streak"] + 1, 10)  # max streak multiplier 10x
        elif elapsed > (day_in_seconds * 2):
            # Broken streak (inactive for over 2 days)
            stats["streak"] = 0
    else:
        stats["streak"] = 1

    # Calculate multiplier factor
    multiplier = 1.0 + (stats["streak"] * 0.1)  # each streak day adds 10%
    actual_xp = int(amount * multiplier)
    stats["xp"] += actual_xp
    stats["last_active"] = now
    
    # Determine Level-up (Threshold: Level * 1000 XP)
    # E.g. Level 1 -> 2 needs 1000 XP, Level 2 -> 3 needs 2000 XP, etc.
    xp_for_next = stats["level"] * 1000
    leveled_up = False
    while stats["xp"] >= xp_for_next:
        stats["xp"] -= xp_for_next
        stats["level"] += 1
        xp_for_next = stats["level"] * 1000
        leveled_up = True
        
    save_game_stats(stats)
    
    if leveled_up:
        return (f"🎉 Congratulations! You earned {actual_xp} XP for {activity_name} "
                f"with a {int(multiplier * 100)}% streak bonus! "
                f"You have leveled up to Level {stats['level']}!")
    else:
        return (f"👍 Awesome! +{actual_xp} XP earned for {activity_name}. "
                f"Keep up the streak!")

def complete_focus_session() -> str:
    """Completes a focus session and awards milestone XP."""
    stats = load_game_stats()
    stats["sessions_completed"] += 1
    save_game_stats(stats)
    
    # Award large focus milestone XP
    return award_xp(500, "completing a deep focus pomodoro session")

def get_stats_briefing() -> str:
    """Generates a text summary of level statistics for spoken morning briefings."""
    stats = load_game_stats()
    streak_msg = f"with a {stats['streak']} day focus streak" if stats["streak"] > 0 else "Start a new focus streak today!"
    return (f"You are at Level {stats['level']} with {stats['xp']} points remaining "
            f"for your next level. You have completed {stats['sessions_completed']} "
            f"sessions, {streak_msg}.")
