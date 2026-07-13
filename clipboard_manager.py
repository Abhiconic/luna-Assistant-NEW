import pyperclip

def read_clipboard() -> str:
    content = pyperclip.paste()
    if not content or not str(content).strip():
        return "Your clipboard is currently empty."
    content_str = str(content)
    if len(content_str) > 500:
        return "Your clipboard contains a long text. Here is the beginning: " + content_str[:200] + "..."
    return "Your clipboard says: " + content_str

def write_clipboard(text: str) -> str:
    pyperclip.copy(text)
    return f"I've copied '{text}' to your clipboard."

def clear_clipboard() -> str:
    pyperclip.copy("")
    return "I have cleared your clipboard."

def handle_clipboard(action: str, text: str = "") -> str:
    action = action.lower()
    if action == "read":
        return read_clipboard()
    if action == "write":
        return write_clipboard(text)
    if action == "clear":
        return clear_clipboard()
    return "I'm not sure what you want to do with the clipboard."
