import time
import sys

def measure(name, func):
    t0 = time.time()
    func()
    t1 = time.time()
    print(f"Import {name:30} took {t1-t0:6.3f} seconds")

print("Measuring import times:")
measure("customtkinter", lambda: __import__("customtkinter"))
measure("PIL", lambda: __import__("PIL"))
measure("sounddevice", lambda: __import__("sounddevice"))
measure("soundfile", lambda: __import__("soundfile"))
measure("numpy", lambda: __import__("numpy"))
measure("pyttsx3", lambda: __import__("pyttsx3"))
measure("google.generativeai", lambda: __import__("google.generativeai"))
measure("googleapiclient.discovery", lambda: __import__("googleapiclient.discovery"))
measure("googleapiclient.http", lambda: __import__("googleapiclient.http"))
measure("google_auth_oauthlib.flow", lambda: __import__("google_auth_oauthlib.flow"))
