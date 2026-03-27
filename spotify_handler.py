import re
from spotapi import PublicPlaylist

def get_playlist_tracks(UsrPlaylist): # Changed name and added argument
    # UsrPlaylist is now passed in from autodownload.py
    playlist = PublicPlaylist(UsrPlaylist)

    tracks = []
    artists = []

    for batch in playlist.paginate_playlist():
        for item in batch.get('items', []):
            try:
                track_data = item['itemV2']['data']
                track_name = track_data.get('name')
                if not track_name: continue
                
                artists_list = track_data['artists']['items']
                all_artist_names = " ".join(artist['profile']['name'] for artist in artists_list)
                
                # CLEANING: Remove characters that Soulseek's search.py uses for operators
                clean_name = re.sub(r'[-()*]', ' ', track_name)
                clean_artists = re.sub(r'[-()*]', ' ', all_artist_names)
                
                tracks.append(clean_name)
                artists.append(clean_artists)
            except (KeyError, TypeError):
                pass

    complete_track = []
    for track, artist in zip(tracks, artists):
        combined = f"{track} {artist}"
        complete_track.append(" ".join(combined.split())) 

    return complete_track