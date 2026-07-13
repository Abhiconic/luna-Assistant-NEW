import os
import shutil

def get_desktop_path():
    return os.path.join(os.path.expanduser("~"), "Desktop")

def get_documents_path():
    return os.path.join(os.path.expanduser("~"), "Documents")

def get_downloads_path():
    return os.path.join(os.path.expanduser("~"), "Downloads")

def resolve_location(location: str) -> str:
    loc = location.lower()
    if "desktop" in loc:
        return get_desktop_path()
    if "document" in loc:
        return get_documents_path()
    if "download" in loc:
        return get_downloads_path()
    return get_desktop_path()  # default to desktop

def create_item(name: str, item_type: str, location: str) -> str:
    base_path = resolve_location(location)
    target = os.path.join(base_path, name)
    
    try:
        if item_type == "folder" or item_type == "directory":
            os.makedirs(target, exist_ok=True)
            return f"I have created the folder {name}."
        else:
            # create file
            if "." not in name:
                name += ".txt"
            target = os.path.join(base_path, name)
            with open(target, 'w') as f:
                f.write("")
            return f"I have created the file {name}."
    except Exception as e:
        return f"I couldn't create it because: {e}"

def delete_item(name: str, location: str) -> str:
    base_path = resolve_location(location)
    target = os.path.join(base_path, name)
    
    if not os.path.exists(target):
        # try adding .txt
        if os.path.exists(target + ".txt"):
            target += ".txt"
        else:
            return f"I couldn't find {name} in {location}."
            
    try:
        if os.path.isdir(target):
            shutil.rmtree(target)
            return f"Deleted folder {name}."
        else:
            os.remove(target)
            return f"Deleted file {name}."
    except Exception as e:
        return f"Failed to delete: {e}"

def list_files(location: str) -> str:
    base_path = resolve_location(location)
    try:
        items = os.listdir(base_path)
        if not items:
            return f"The {location} folder is empty."
        files = [f for f in items if os.path.isfile(os.path.join(base_path, f))]
        folders = [f for f in items if os.path.isdir(os.path.join(base_path, f))]
        
        limit = 5
        res = f"There are {len(folders)} folders and {len(files)} files. "
        if items:
            res += "Some items are: " + ", ".join(items[:limit])
        return res
    except Exception as e:
        return "I couldn't read that folder."

def handle_file_manager(action: str, item_type: str, name: str, location: str) -> str:
    action = action.lower()
    if not location:
        location = "desktop"
    
    if action in ("create", "make"):
        return create_item(name, item_type, location)
    if action in ("delete", "remove"):
        return delete_item(name, location)
    if action in ("list", "show"):
        return list_files(location)
        
    return "I don't know how to do that with files."
