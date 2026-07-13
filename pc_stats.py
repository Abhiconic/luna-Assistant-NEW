import psutil
import platform
import time

def get_cpu_usage() -> str:
    usage = psutil.cpu_percent(interval=0.5)
    return f"Your CPU usage is currently at {usage} percent."

def get_ram_usage() -> str:
    mem = psutil.virtual_memory()
    percent = mem.percent
    used_gb = round(mem.used / (1024**3), 1)
    total_gb = round(mem.total / (1024**3), 1)
    return f"You are using {percent} percent of your RAM, which is {used_gb} gigabytes out of {total_gb} gigabytes."

def get_battery_level() -> str:
    if not hasattr(psutil, "sensors_battery"):
        return "I can't read the battery on this system."
    battery = psutil.sensors_battery()
    if battery is None:
        return "No battery detected on this system."
    plugged = "plugged in" if battery.power_plugged else "on battery power"
    return f"Your battery is at {battery.percent} percent, and it is {plugged}."

def get_disk_space() -> str:
    disk = psutil.disk_usage('/')
    percent = disk.percent
    free_gb = round(disk.free / (1024**3), 1)
    return f"Your main drive is {percent} percent full, with {free_gb} gigabytes of free space remaining."

def get_running_processes() -> str:
    count = len(psutil.pids())
    return f"You currently have {count} active background processes running."

def get_system_health() -> str:
    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory().percent
    disk = psutil.disk_usage('/').percent
    health = "Everything looks good."
    if cpu > 85:
        health = "Your CPU usage is quite high."
    if mem > 85:
        health += " You are almost out of RAM."
    if disk > 90:
        health += " Your storage is getting full."
    return f"CPU is at {cpu} percent, RAM is at {mem} percent. {health}"

def get_conversational_stats(lang: str = "en") -> str:
    # CPU
    cpu_percent = psutil.cpu_percent(interval=0.5)
    
    # Memory
    mem = psutil.virtual_memory()
    mem_used = round(mem.used / (1024**3), 1)
    mem_total = round(mem.total / (1024**3), 1)
    mem_pct = mem.percent
    
    # Disks
    disks = []
    try:
        for part in psutil.disk_partitions(all=False):
            if not part.mountpoint:
                continue
            if 'cdrom' in part.opts or part.fstype == '':
                continue
            try:
                usage = psutil.disk_usage(part.mountpoint)
                total_gb = round(usage.total / (1024**3))
                free_gb = round(usage.free / (1024**3))
                used_gb = total_gb - free_gb
                percent = usage.percent
                drive_name = part.mountpoint.split(':')[0] + ":" if ':' in part.mountpoint else part.mountpoint
                if drive_name and not any(d['drive'] == drive_name for d in disks):
                    disks.append({
                        "drive": drive_name,
                        "total": total_gb,
                        "free": free_gb,
                        "used": used_gb,
                        "percent": percent
                    })
            except Exception:
                pass
    except Exception:
        pass
        
    # Platform
    plat = platform.system()
    plat_display = "Windows" if plat == "Windows" or plat == "win32" else "macOS" if plat == "Darwin" else plat
        
    # Uptime
    try:
        boot_time = psutil.boot_time()
        uptime_secs = time.time() - boot_time
    except Exception:
        uptime_secs = 0
        
    def format_uptime(seconds, lang="en"):
        d = int(seconds // 86400)
        h = int((seconds % 86400) // 3600)
        m = int((seconds % 3600) // 60)
        parts = []
        if lang == "hi":
            if d > 0:
                parts.append(f"{d} दिन")
            if h > 0 or d > 0:
                parts.append(f"{h} घंटे")
            parts.append(f"{m} मिनट")
            return " ".join(parts)
        else:
            if d > 0:
                parts.append(f"{d}d")
            if h > 0 or d > 0:
                parts.append(f"{h}h")
            parts.append(f"{m}m")
            return " ".join(parts)
        
    uptime_str = format_uptime(uptime_secs, lang=lang)

    if lang == "hi":
        # Translate CPU load status
        if cpu_percent > 80:
            cpu_status = "यह अभी काफी गर्म चल रहा है।"
        elif cpu_percent > 50:
            cpu_status = "मध्यम लोड है।"
        else:
            cpu_status = "यह बिल्कुल शांत और ठंडा है।"
            
        # Battery
        battery_str = ""
        if hasattr(psutil, "sensors_battery"):
            battery = psutil.sensors_battery()
            if battery is not None:
                plugged = "चार्जर से जुड़ा है" if battery.power_plugged else "बैटरी पावर पर है"
                battery_str = f"बैटरी अभी **{battery.percent}%** है ({plugged})।"
            else:
                battery_str = "बैटरी की स्थिति लागू नहीं होती (AC पावर पर चल रहा है)।"
        else:
            battery_str = "बैटरी की स्थिति उपलब्ध नहीं है।"
            
        response = "यहाँ आपके PC की वर्तमान स्थिति है:\n\n"
        response += f"प्रोसेसर का उपयोग (Processor usage) **{cpu_percent}%** है - {cpu_status}\n\n"
        response += f"रैम का उपयोग (RAM usage) **{mem_pct}%** है ({mem_used} GB / {mem_total} GB)।"
        if mem_pct > 85:
            response += " रैम बहुत कम बची है, कुछ ऐप्स बंद करने की ज़रूरत है।"
        elif mem_pct > 60:
            response += " सामान्य उपयोग है, चिंता की कोई बात नहीं है।"
        else:
            response += " काफी रैम उपलब्ध है।"
        response += "\n\n"
        response += battery_str
        
        if disks:
            response += "\n\n"
            for disk in disks:
                response += f"**{disk['drive']} ड्राइव** में **{disk['free']} GB** खाली जगह है, कुल {disk['total']} GB में से (उपयोग: {disk['percent']}%)."
                if disk['percent'] > 90:
                    response += " ⚠️ स्टोरेज लगभग भर गया है!"
                response += " "
                
        response += f"\n\nआप **{plat_display}** पर हैं और सिस्टम **{uptime_str}** से चल रहा है।"
        return response
    else:
        # Battery
        battery_str = ""
        if hasattr(psutil, "sensors_battery"):
            battery = psutil.sensors_battery()
            if battery is not None:
                plugged = "plugged in" if battery.power_plugged else "on battery power"
                battery_str = f"Battery is at **{battery.percent}%** ({plugged})."
            else:
                battery_str = "Battery information is not applicable (running on AC power)."
        else:
            battery_str = "Battery information is not applicable."

        response = "Here's what's going on with your PC right now:\n\n"
        response += f"Processor usage is at **{cpu_percent}%**"
        response += " - running pretty hot right now." if cpu_percent > 80 else " - moderate load." if cpu_percent > 50 else " - nice and chill."
        response += "\n\n"
        
        response += f"RAM usage is at **{mem_pct}%** ({mem_used} GB out of {mem_total} GB)."
        if mem_pct > 85:
            response += " You're running low on memory, might want to close some apps."
        elif mem_pct > 60:
            response += " Normal usage, nothing to worry about."
        else:
            response += " Plenty of memory available."
        response += "\n\n"
        
        response += battery_str
        
        if disks:
            response += "\n\n"
            for disk in disks:
                response += f"**{disk['drive']} drive** has **{disk['free']} GB free** out of {disk['total']} GB ({disk['used']} GB used, {disk['percent']}%)."
                if disk['percent'] > 90:
                    response += " ⚠️ Almost full!"
                response += " "
                
        response += f"\n\nYou're on **{plat_display}** and the system has been running for **{uptime_str}**."
        return response

def handle_pc_stats(action: str, lang: str = "en") -> str:
    action = action.lower()
    if action == "cpu":
        return get_cpu_usage()
    if action in ("ram", "memory"):
        return get_ram_usage()
    if action == "battery":
        return get_battery_level()
    if action in ("disk", "storage", "space"):
        return get_disk_space()
    if action == "processes":
        return get_running_processes()
    if action == "brief":
        return get_system_health()
    if action in ("health", "report", "system", "all"):
        return get_conversational_stats(lang=lang)
    return "I couldn't get that specific stat."
