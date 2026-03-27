import os
import sys
import time
import threading
import re
import unicodedata
import subprocess
import shutil

# Import your Spotify handler
from spotify_handler import get_playlist_tracks

# Import the Soulseek wrapper
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from demo import MySlskApplication

# 1. SETUP DOWNLOAD DIRECTORY
base_dir = os.path.dirname(os.path.abspath(__file__))
custom_downloads_dir = os.path.join(base_dir, "Downloaded")
if not os.path.exists(custom_downloads_dir):
    os.makedirs(custom_downloads_dir)

# Global blacklist to avoid users who timeout
bad_users = set()

# Define our audio formats
LOSSLESS_EXTS = ('.flac', '.wav', '.alac', '.aiff')
LOSSY_EXTS = ('.mp3', '.m4a', '.aac', '.ogg')
ALL_AUDIO_EXTS = LOSSLESS_EXTS + LOSSY_EXTS

def wipe_ghost_queue():
    """Deletes the hidden Nicotine+ cache so old downloads don't resume."""
    data_dir = os.path.join(base_dir, "data")
    incomplete_dir = os.path.join(data_dir, "incomplete")
    downloads_json = os.path.join(data_dir, "downloads.json") # The hidden culprit!
    
    print("[*] Wiping old ghost downloads...")
    if os.path.exists(incomplete_dir):
        try:
            shutil.rmtree(incomplete_dir)
            os.makedirs(incomplete_dir)
        except Exception: pass
            
    if os.path.exists(downloads_json):
        try:
            os.remove(downloads_json)
        except Exception: pass
        
def clean_query_text(text):
    """ Fixes accents (í -> i), smart quotes, and removes junk symbols """
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
    text = text.replace("’", "'").replace("‘", "'")
    text = re.sub(r"[^a-zA-Z0-9\s']", ' ', text)
    text = text.lower().replace("feat", " ").replace("ft", " ")
    return " ".join(text.split())

def process_download(slsk_app, raw_query):
    # Shorten the query to just the first 5 words to avoid Soulseek search failing
    parts = raw_query.split()
    short_query = " ".join(parts[:5]) 
    
    search_query = clean_query_text(short_query)
    print(f"\n--- Searching: {search_query} ---")

    # 2. CREATE INDIVIDUAL SONG FOLDER
    safe_folder_name = re.sub(r'[\\/*?:"<>|]', "", raw_query).strip()
    song_dir = os.path.join(custom_downloads_dir, safe_folder_name)
    if not os.path.exists(song_dir):
        os.makedirs(song_dir)
    
    # Do the actual Soulseek search
    token = slsk_app.search(search_query)
    time.sleep(12) # Wait 12 seconds for peers to respond
    slsk_app.stop_search(token)
    
    results = slsk_app.get_and_clear_search_results(token)
    
    if not results:
        print(f"[-] No results for '{search_query}'")
        return

    # Filter and score results (Lossless = 2, Lossy = 1)
    scored_results = []
    for r in results:
        filename = r['file'].lower()
        if r['user'] in bad_users: continue
        
        if filename.endswith(LOSSLESS_EXTS):
            score = 2
        elif filename.endswith(LOSSY_EXTS):
            score = 1
        else:
            continue # Ignore random text files, jpgs, etc.
            
        scored_results.append((score, r))

    if not scored_results:
        print(f"[-] No audio files found for '{search_query}'")
        return

    # Sort results highest score first (Lossless), then by availability
    scored_results.sort(key=lambda x: x[0], reverse=True)

    # Loop through best results and try downloading
    # Loop through best results and try downloading
    for score, match in scored_results:
        user, file = match['user'], match['file']
        quality = "LOSSLESS" if score == 2 else "LOSSY"
        print(f"[+] Attempting ({quality}): {os.path.basename(file)} from {user}")
        
        # Start the transfer, pointing to the specific song folder
        transfer = slsk_app.download_file(user, file, path=song_dir)
        
        if not transfer:
            print(f"[-] {user} is unavailable or offline. Trying next...")
            continue

        # THE CRITICAL WAIT LOOP
        start_wait = time.time()
        while True:
            status = transfer.status 

            if status in ['Finished', 'Complete']:
                print(f"\n[!] Success: {os.path.basename(file)} is finished.")
                
                # 3. INSTANT FOLDER FLATTENING
                for root, dirs, files in os.walk(song_dir, topdown=False):
                    for f in files:
                        if f.lower().endswith(ALL_AUDIO_EXTS):
                            src = os.path.join(root, f)
                            dst = os.path.join(song_dir, f)
                            if src != dst:
                                if os.path.exists(dst):
                                    base, ext = os.path.splitext(f)
                                    dst = os.path.join(song_dir, f"{base}_copy{ext}")
                                shutil.move(src, dst)
                    
                    if root != song_dir:
                        try: os.rmdir(root)
                        except OSError: pass
                            
                return True 
            
            if status == 'Downloading':
                if transfer.size > 0:
                    perc = (transfer.last_byte_offset / transfer.size) * 100
                    print(f"[*] {perc:.1f}% downloading... ", end="\r")
                start_wait = time.time() 

            elif status in ['Errored', 'Aborted', 'Cancelled', 'Timed Out']:
                print(f"\n[-] {user} failed. Trying next match...")
                break 
                
            elif status == 'Queued':
                print(f"\n[-] User {user} has a queue. Skipping to find a faster source...")
                break 

            if time.time() - start_wait > 30:
                print(f"\n[-] {user} stalled. Moving on.")
                break 
            
            time.sleep(1)
            
    # If the loop finishes without returning True, we are completely out of options
    print(f"[-] Exhausted all sources for '{search_query}'. Skipping this song.")

def main():
    url = input('Enter Spotify playlist URL: ')
    song_list = get_playlist_tracks(url)

    if not song_list:
        print("[-] List is empty.")
        return

    # WIPE THE GHOSTS BEFORE WE START THE APP
    wipe_ghost_queue()

    slsk_app = MySlskApplication()
    threading.Thread(target=slsk_app.run, daemon=True).start()

    print("[*] Logging into Soulseek (10s)...")
    time.sleep(10)

    try:
        for song in song_list:
            process_download(slsk_app, song)
    except Exception as e:
        print(f"\n[!] SCRIPT CRASHED: {e}")
    finally:
        print("\n[*] All playlist tasks processed.")
        time.sleep(3) # Let the file system catch up
        # Open the folder automatically
        subprocess.Popen(f'explorer "{custom_downloads_dir}"')
        os._exit(0)

if __name__ == "__main__":
    main()