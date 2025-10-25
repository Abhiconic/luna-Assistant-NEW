import pywhatkit as kit

def play_song(song_name):
    print(f"Playing: {song_name} on YouTube...")
    kit.playonyt(song_name)

if __name__ == "__main__":
    while True:
        text = input("Enter song name (or 'quit' to exit): ")
        if text.lower() in ("quit", "exit"):
            break
        play_song(text)
