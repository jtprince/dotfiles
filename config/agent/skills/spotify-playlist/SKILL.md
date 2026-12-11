---
name: spotify-playlist
description: >
  Get the track list of a public Spotify playlist (title, artists, Spotify track
  ids and links, and optionally album, release date and ISRC) without logging in.
  Use whenever the user gives an open.spotify.com/playlist link, a
  spotify:playlist: URI, or asks about the songs in a Spotify playlist. Never
  tell the user the song list was not visible before running this skill.
---

# spotify-playlist

`open.spotify.com/playlist/<id>` is a JavaScript app, so a plain fetch of it
returns an empty shell. The same data is public elsewhere: the embed page
(`open.spotify.com/embed/playlist/<id>`) carries the playlist as JSON, and the
track pages carry album and release date in meta tags. A missing song list is
therefore never a reason to stop or to ask the user for it.

## Procedure

1. Run the script in this skill's directory:

   ```bash
   python3 <skill-dir>/spotify_playlist.py '<playlist link, URI or id>'
   ```

   Options: `--details` adds album, album link and release date (one request
   per track, so use it when album or year matters). `--format md` prints a
   table to paste into a reply. `--format tsv` prints tab-separated rows.
   Quote the link, because zsh treats `?` in `?si=` as a glob.

2. Read the JSON header. `returned` is the number of tracks obtained,
   `declared_total` is the playlist's own count, and `truncated` is true when
   `returned < declared_total`. Exit code 0 means the full list, 3 means a
   partial list, 1 means nothing was obtained.

3. Continue the user's actual task with the tracks. If the list is truncated,
   say "using the first N of M tracks" once and carry on.

## If the script fails

Work down this list and stop at the first step that yields tracks:

1. WebFetch `https://open.spotify.com/embed/playlist/<id>` and read the
   `__NEXT_DATA__` JSON (`props.pageProps.state.data.entity.trackList`).
2. Fetch `https://open.spotify.com/playlist/<id>` with User-Agent `Mozilla/5.0`
   and read the `music:song` meta tags (track links) and `og:` tags. A full
   browser User-Agent gets the JavaScript shell without these tags.
3. Web-search the playlist name and owner.

Ask the user for the list only after all of these fail, and say what each
attempt returned.

## Limits

- The embed page holds about 100 tracks. For longer playlists the script uses
  the Spotify Web API when `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` are
  set (a free app at developer.spotify.com, client-credentials flow). That
  path also adds ISRC codes.
- Private playlists cannot be read by any of these routes.
- Use song titles, artists and widely known themes of the songs. Do not
  reproduce lyrics.
