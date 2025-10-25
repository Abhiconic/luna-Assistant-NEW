import speech_recognition as sr
import webbrowser
import pyttsx3
import requests
from google import genai
from google.genai import types
import pygame
import os
import pywhatkit as kit
import threading
import asyncio
import edge_tts

r = sr.Recognizer()


newsapi = "a4e6b8d0192f4bf3a9a5eb6b1aed52bb"

stop_flag = False  # Global flag to stop speaking


def listen_background():
    # """Continuously listen for 'stop' while speaking."""
    global stop_flag
    local_recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            local_recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("Listening for STOP command...")
            audio = local_recognizer.listen(source, timeout=3, phrase_time_limit=3)
            text = local_recognizer.recognize_google(audio).lower()
            if "stop" in text:
                stop_flag = True
                pygame.mixer.music.stop()
                print("Speech stopped by voice command.")
    except sr.WaitTimeoutError:
        pass
    except Exception as e:
        pass


async def edge_tts_async(text):
    communicate = edge_tts.Communicate(
        text,
        "en-IN-NeerjaNeural",  # Indian male voice
        rate="+15%"             # faster speech
    ) 
    await communicate.save("commands.mp3")


def speak(text):
    # """Speak text using Edge-TTS + pygame and allow voice interruption."""
    global stop_flag
    stop_flag = False

    # Generate speech asynchronously
    asyncio.run(edge_tts_async(text))

    # Initialize Pygame
    pygame.init()
    pygame.mixer.init()
    pygame.mixer.music.load("commands.mp3")
    pygame.mixer.music.play()

    # Start background thread to listen for "stop"
    listener_thread = threading.Thread(target=listen_background)
    listener_thread.daemon = True
    listener_thread.start()

    # Keep running while music plays
    while pygame.mixer.music.get_busy():
        if stop_flag:
            break
        pygame.time.Clock().tick(10)

    pygame.mixer.music.unload()
    os.remove("commands.mp3")


# def speak_old(text):
#     engine = pyttsx3.init('sapi5')
#     engine.say(text)
#     engine.runAndWait()

def AIProcess(command):
    client = genai.Client(api_key="AIzaSyCQz3IzORsZ4tjcKb_AGgLgjCKn-SNkQEo",)

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents = f"Answer briefly and clearly in 2-3 sentences: {(command)}",
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_budget=0) # Disables thinking
        ),
    )

    return response.text.replace("*", "")

def shutdown_pc():
    os.system("shutdown /s /t 1")

# def play_song(song_name):
#     speak(f"Playing: {song_name} on YouTube...")
#     kit.playonyt(song_name)
            

def processCommand(c):
    if "open google" in c.lower():
        webbrowser.open("https://google.com")
    elif "open youtube" in c.lower():
        webbrowser.open("https://www.youtube.com")
    elif "open flipkart" in c.lower():
        webbrowser.open("https://www.flipkart.com")
    elif "open facebook" in c.lower():
        webbrowser.open("https://facebook.com")
    elif "open linkedin" in c.lower():
        webbrowser.open("https://linkedin.com")
    # elif c.lower().startswith("play"):
    #     song = c.lower().split(" ")[1]
    #     link = musicLibrary.music[song]
    #     webbrowser.open(link)
        
    elif c.lower().startswith("play"):
        # Get everything after the word 'play'
        song = " ".join(c.lower().split(" ")[1:])
        if song.strip():
            speak(f"Playing {song} on YouTube")
            kit.playonyt(song)   # Plays song on YouTube
        else:
            speak("Please say the song name after 'play'")

    elif "news" in c.lower():
        r = requests.get(f"https://newsapi.org/v2/everything?q=India&language=en&sortBy=publishedAt&apiKey={newsapi}")
        if r.status_code == 200:
            # Parse the JSON response
            data = r.json()
            articles = data.get('articles', [])

        if not articles:
            speak("Sorry, I couldn't find any news right now.")
        else:
            speak("Here are the top headlines.")
            # Speak only first 3 headlines
            for article in articles[:4]:
                title = article.get('title', '')
                if title:
                    speak(title)
    elif "shutdown" in c.lower() or "shut down" in c.lower():
        shutdown_pc()

        
    else:
        # Let Google Gemini handle the request
        output = AIProcess(c)
        speak(output)



if __name__ == "__main__":
    speak("Initializing ......")
    while True:
        #Listen for the wake word "hELLO"
        # obtain audio from the microphone
        r = sr.Recognizer()
        
        print("Recognizing...")
        try:
            with sr.Microphone() as source:
                print("Say 'OK Luna' to activate.")
                r.adjust_for_ambient_noise(source, duration=0.5)
                audio = r.listen(source, timeout=3)
                word = r.recognize_google(audio)
            if(word.lower() == "ok luna" or word.lower() == "okay luna"):
                speak("Yes master, I'm listening.")
                # Listen For Command
                with sr.Microphone() as source:
                    print("Listening for command...")
                    audio = r.listen(source, timeout=10)
                    command = r.recognize_google(audio)

                    print(command)
                    processCommand(command)
                    
        except sr.WaitTimeoutError:
            pass
        except Exception as e:
            print("Error; {0}".format(e))