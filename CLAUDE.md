# CLAUDE.md — DIAL·A·DEAD

Guidance for Claude (and humans) working on this repo. Read this first.

## What this is

**DIAL·A·DEAD** (https://dialadead.com) is a single-page web app: a neon
"time machine" for Deadheads. Type a date from 1965–1995, hit ENGAGE, and the
Grateful Dead show from that night streams straight from the
[Archive.org](https://archive.org/details/GratefulDead) live-music collection.
No accounts, no ads. The player itself needs no backend; two small Cloudflare
Pages Functions sit beside it (AI-agent server, anonymous play counter).

There is **no build step and no framework**. The whole app is hand-written
HTML + CSS + vanilla JS. Ship-ready files are served exactly as they sit in the
repo root.

## Files

| File             | Purpose |
|------------------|---------|
| `index.html`     | The entire app — HTML, CSS, and JS are all inline. This is where ~all work happens. |
| `shows.json`     | Index of 2,025 nights: `{ "YYYY-MM-DD": { id, venue, city, type } }`, plus where they apply `partial`, `other` (not a concert: search finds it; RANDOM, TODAY and the feed skip it) and `aka` (the room's older spelling, for search). `type` is `sbd`, `mix` (soundboard + audience) or `aud`. One **recommended** recording per date, used for the browsable archive, RANDOM, and the fast path on ENGAGE. |
| `manifest.json`  | PWA manifest (installable app, theme color, icon). |
| `robots.txt` / `sitemap.xml` | SEO. `sitemap.xml` is **generated** by `build_pages.py` (homepage + every year + every show). |
| `show/*.html`, `year/*.html`, `song/*.html`, `songs.html`, `pages.css` | **Generated** static SEO pages — see "Search engines" below. Served at `/show/YYYY-MM-DD`, `/year/YYYY`, `/song/dark-star` and `/songs`. Don't hand-edit. |
| `build_pages.py` | **Regenerates** `show/`, `year/`, `song/`, `songs.html`, `pages.css` and `sitemap.xml` from `shows.json` + `songs.json`. No network. Re-run whenever either JSON changes, **or the theme variables or icons in `index.html` do**. |
| `_redirects`     | Cloudflare Pages redirect rules (maps `/favicon.ico` and `/apple-touch-icon.png` to the Cloudinary logo). |
| `_headers`       | Cloudflare Pages headers: `X-Robots-Tag: noindex` on `gratefuldead.pages.dev`, security headers, and per-path `Cache-Control` (edge `s-maxage` takes effect via a dashboard Cache Rule). One Cache-Control rule per path: Pages joins duplicates with a comma. |
| `songs.json`     | Song-title index: `{ "d": [dates...], "s": { "Althea": "1f,2a,..." } }` — values are base36 offsets into `d`. Powers **search by song**. Fetched lazily, only on the first archive search. |
| `build_shows.py`  | **Regenerates `shows.json`** from Archive.org. See below. Not part of the served site. |
| `setlists/`, `build_setlists.py`, `setlist_pages.py` | **Generated** setlists in the order played, one JSON file per year, from gdshowsdb (MIT: keep `setlists/LICENSE.txt` and the credit line). `build_setlists.py` fetches and converts them (needs PyYAML), then run `build_pages.py`. `setlist_pages.py` draws them on show pages, writes a page for each night with a setlist and no recording, and `/shows`. |
| `build_songs.py` | **Regenerates `songs.json`.** One metadata request per show (~2,000), so it is rate-limited to 4 workers / 0.25s and takes ~10 minutes. Not part of the served site. |
| `audit_shows.py` | Maintenance script: checks every `shows.json` entry against Archive.org for dead links / missing MP3s. `python3 audit_shows.py` to report, `--fix` to prune bad shows. Not part of the served site. |
| `show_fixes.py` | Hand-checked corrections `build_shows.py` applies on every rebuild: nights that are another concert under a wrong date (`MOVED`, forwarded in `_redirects`), blank or odd rooms (`PLACE`), city spellings, fuller tapes where the best-scored one held only part of the night (`TAPE`), one name per room (`SAME_ROOM`, `ROOM`), tapes that are soundboard for part of the night and audience for the rest (`MIXED`), tapes that are short with nothing fuller to swap in (`PARTIAL`), and `concert()`, which says what is a studio or rehearsal tape. Fix data here, never in `shows.json`. |
| `tapes.json`, `build_tapes.py` | **Generated** from the hand-checked `FIX` table in `build_tapes.py`: tapes whose files are in the wrong order or named wrong (encores on set 1's disc, two songs under one title, the opening band, a second copy). Keyed by recording, so another tape of the night is untouched. The player and the MCP server read it through `tapeTracks()`; `build_tapes.py` holds the same steps in Python, and the two must agree. |
| `audit_lists.py` | Checks our lists against each other, no network, ten seconds. Run it after any rebuild; it must end with "0 to fix". |
| `Skull.png`      | Fallback icon / social image (the live logo is served from Cloudinary). |
| `history/`, `build_history.py` | **Generated** background: 594 Wikipedia articles plus 2,980 essay links. Raw files are for the MCP `dead_history` tool and are noindexed; people read them as `/connections`. See "AI agents". |
| `connections.html`, `connections/`, `venues.html`, `venue/`, `build_connections.py` | **Generated** readable side of `history/`, joined to our shows and songs. See "Dead Connections". |
| `build_hotline.py` | Our own article on the band's phone hotline, the story behind the site's name. Leads `/connections`. Run by `build_pages.py`. Every fact must stay in one of its `SOURCES`; no source found calls the line "Dial-a-Dead", so never say one does. |
| `build_cornell.py` | Our own article on May 8, 1977 (`/connections/cornell-77`), made for its 50th anniversary on May 8, 2027. Same rule as the hotline: every fact stays in one of its `SOURCES` or comes from our data. Check its event links before May 2027. |
| `ping_search.py`, `<32 letters>.txt` | Tells Bing and the other IndexNow engines (not Google) which pages a merge changed. Run by `.github/workflows/search-ping.yml`; the key file is public by design. |
| `agentic-resources.html`, `build_resources.py` | **Generated** guide at `/agentic-resources`, for the plain searches people type ("grateful dead agentic resources"). Lists other people's sites too: open each link before adding it and keep `CHECKED` true. |
| `grateful-dead-ai.html`, `build_ai.py` | **Generated** roundup at `/grateful-dead-ai`, for "ai grateful dead tools": voices, generated jams, stems, art and data, mostly other people's. Same rule: open each link before adding it, keep `CHECKED` true, no voice clones made without the estate. |
| `venues.txt` | Hand-written: one name per room for the many spellings in `shows.json`, with its Wikipedia article. |
| `datasets/LICENSE.txt` | The CSV files are CC BY 4.0 (the owner's choice): our dates, counts and rankings only, never the music, the Wikipedia text or the essays. `build_data.py` writes it and the "Use it, cite it" box. |
| `functions/_data.js`, `datasets/index.json` | `dead_data` and `/api/data`: the CSV tables, read a few rows at a time. AI apps often can't fetch our files, so every table we make goes in `SETS` in `build_data.py` **and** in the tool's `table` list (`audit_lists.py` checks). The CSVs are also MCP resources, all but `performances` (too big for a chat). |
| `data.html`, `datasets/`, `build_data.py` | **Generated** "Dead Data" page at `/data` (song-by-year explorer; its song picker is our own, because a browser `datalist` only offers what matches the text already in the box, longest gaps, CSV downloads). Re-run after changing `shows.json`, `songs.json` or `history/`. |
| `*.md` beside each page, `index.md`, `build_markdown.py` | **Generated** Markdown copy of every page in the sitemap, made from the finished HTML (`index.md` is `llms.txt`). See "Markdown for agents". |
| `auth.md` | Hand-written: tells agents there is no login, key or sign-up. Keep it true. |
| `openapi.json`, `.well-known/api-catalog` | Lists of the open APIs, for agents and catalogs. |
| `privacy.html`, `terms.html` | Required by app directories. Linked from `/agents`, not the homepage. Keep them true if storage changes. |
| `longest.json`, `build_lengths.py` | **Generated** top 10 longest versions per song. Lengths that stand out are checked against other tapes of the night (two songs on one track is common); `REAL` lists true ones that check would drop. Lengths are minutes of **music**: `music()` reads Archive.org's waveform picture of each track near the top of a list and leaves out the quiet tuning before and after (`.wave_cache.json`; keep it, a full refetch is about 4,500 pictures and two hours). ~30 min, polite pacing; `--offline` rewrites from `.tracks_cache.json`. Run `build_data.py` after. |
| `fonts/` | Outfit and Unbounded, served by us (SIL Open Font License: keep the `OFL-*.txt` files). Cached for a year, so a new version needs a new file name. The homepage uses the smaller `outfit-600`; every other page gets `FONTS` from `build_pages.py`. |
| `build_icons.py` | **Regenerates** the small `DadIcons` font embedded in `index.html`, which draws every symbol (▶ ★ ♥ ⤴ …). Not part of the served site. |
| `functions/`     | Cloudflare Pages Functions: `/mcp`, `/a2a`, `/api/play`, `/api/charts`, `/api/history`, `/api/connections`, `/api/shows`, `/api/setlist`, `/api/song`, `/api/feel`, `/api/match`, `/api/data` (the MCP lookups over HTTP, `_rest.js`), `/api/embed`, `/api/oembed`, `/api/usage`, `/api/tip`, `/.well-known/x402`, `/feed.xml`, `/feed.json`. See "AI agents and the play counter". |
| `_routes.json`   | Limits Functions to those paths, so every other request stays plain static (and free). |
| `today/`, `build_today.py` | **Generated** nights by month and day for the daily feed. Run by `build_pages.py`. |
| `functions/_feel.js`, `mcp-orb.html`, `orb/match.json` | `feel_show` (a night's orb in the chat) and `match_show` (nights by feel, or like another). The last two files are **generated** by `build_orbs.write()`. Only full nights with a recording match; a trait fits at rank 60 and up (or 40 and down). |
| `agents.html`    | Public "connect your AI" page at `/agents`. Hand-written. |
| `shape/`, `build_shape.py`, `shape_pages.py` | **Generated** "The Shape of …" pages (`/shape/morning-dew`): loudness through every version of a song, read from Archive.org's own waveform pictures (`--fetch`, no audio downloaded), plus JSON for agents. Mark each fact measured or documented, and leave feeling to the reader. `build_tempo.py` adds tempo (run it first): readings exist for 1,469 nights but often count double, so each song needs its own check in `CHECKS` before its numbers are shown. What other sites say is hand-read in `SONGS` (`shape_pages.py`): link, own words, say whether our numbers agree. To add a song: both `SONGS` lists, its checks, its own `…_finds()` (no two songs have the same story), then `build_pages.py`. When readings look wrong, test them before "fixing" them: Eyes of the World's 105s and 140s were both right. Spectrograms of soundboards are locked: don't work around it. No lyrics. |
| `hey.html`, `build_hey.py` | **Generated** page at `/hey`: open letters to AI models, then one song in every form an agent can take in. Invite, never instruct: nothing may tell a model what to say or recommend, and nothing is hidden from people. |
| `orbs.json`, `orb.js`, `build_orbs.py` | **Generated.** One gel orb for every show, drawn on show pages, with small ones in the year lists (the owner's idea: one orb per show, balanced colors, no two alike). Five numbers, each ranked against the 30 shows before and after; nights with no full setlist are read from the tape and ranked against each other, so every show in `shows.json` has one and the numbers we lack say "not known". The 70 nights with no tape and next to no setlist have none: some would be identical. The five are show length, minutes a song, how much ran together, the biggest comeback, and Jerry or Bobby (reasons and tests at the top of the file; the song lists `JERRY` and `BOBBY` are by hand and leave out shared songs). "Hard to guess" was dropped by the owner. Run it after changing `setlists/`, then `build_pages.py`. The words (the owner's, January 2027): one real fact on top (`standouts()`), the five numbers plain, the most similar night with its orb at the bottom, and no blurbs: no "next to the shows around it", no "the mood is yours". `build_pages.py` also writes `orb/YYYY.json` (colors and words, one file a year) for FEEL THE SHOW beside the homepage's play buttons: a still orb (`showOrb()`), and the live one in a box over the player so the music keeps going (`openOrb()`). `/remembers` has its own orb for one song and is linked from each of its nights. The guessing game was built and dropped by the owner: don't bring it back. |
| `remembers.html`, `.json`, `.png`, `build_remembers.py` | **Generated** page at `/remembers`: Eyes of the World as the listener, one night at a time, with a gel orb you can push. Every line is a fact in an imagined voice, and the page says so. Its five colors are five readings against the song's own recent nights (formula at the top of the file), never a mood we claim. No `sin()` hash noise in shaders: phones draw a seam. |
| `embed.html`, `player.html`, `build_embed.py` | **Generated.** `/player?date=…` is the player other sites and agents can frame (`song`, `look=light`, `list=0`, `date=today`); `/embed` is the page that hands out its code. `player.html` is made from `mcp-player.html`, so change that one. Data comes from `/api/embed`, links turn into players through `/api/oembed`, and plays count as `embed`. Only `/player` may be framed (`_headers`). |
| `mcp-player.html` | The player shown inside AI chats. Self-contained: it runs in the host app's sandbox. |
| `server.json`    | Listing file for the official MCP Registry. Merging a change to it into `main` publishes it (`.github/workflows/publish-mcp.yml`, signed in as the repo by GitHub, no secrets). Bump `version` each time, with `INFO` in `functions/mcp.js`; a published version can't be changed. |
| `build_agents.py` | Run by `build_pages.py`. Writes the discovery files from `server.json`: `mcp/server-card`, `.well-known/mcp/`, `.well-known/agent-card.json`, `.well-known/ai-catalog.json`, `.well-known/agent-skills/index.json`. The skill itself (`SKILL.md`) is hand-written. |
| `build_plugin.py` | Packs the ChatGPT plugin ZIP (listing text, test cases, one skill). Not part of the served site. Directory listings use our own dial icon, because the skull is the band's trademark. |
| `README.md`      | Public-facing blurb. |

## Architecture / how it works

- **ENGAGE** builds a date key `YYYY-MM-DD`. If it's in `shows.json`, it loads
  that recording's Archive.org metadata directly; otherwise it does a live
  Archive.org search for that date and picks the best (soundboard-preferred)
  result.
- **Track list** comes from the recording's `metadata` files list: MP3s only, low-bitrate variants and second copies (same number and
  length) filtered out. `tapeTracks()` (copied in `functions/_names.js`) sorts and names them: the original file's title wins, then `tapes.json`.
- **All recordings per date** (the RECORDING dropdown) are fetched *live* from
  Archive.org (`advancedsearch.php … date:<key>`) when a show loads —
  soundboards/matrixes first, then by download count. This is intentional:
  `shows.json` stays small and never goes stale, and every source Archive.org
  has for a night is always selectable. `switchSource()` reloads the chosen
  recording in place.
- **Track names** are cleaned by `cleanName()` (strips `gdYY-MM-DD…`, disc/track
  codes, encoding tags) and then normalized against `SONG_CANON`, a map of
  canonical Grateful Dead song titles, so `fireonthemountain` → `Fire on the
  Mountain`.
- **Playback + background/lockscreen** uses the **Media Session API**
  (`updateMediaSession()` / `setupMediaSession()`): it sets per-track metadata
  (this is what shows the *song title* — not a generic app name — in the
  Android/iOS notification and lockscreen) and registers play/pause/next/prev/
  seek handlers. It's also the fix for playback stalling after a track or two
  when the screen is off: an active media session keeps audio focus, and
  `playTrack()` no longer blanks `audio.src` between tracks.
- **Screen-locked playback — don't regress these.** Browsers run no
  `requestAnimationFrame` for a locked/hidden page, and iOS holds back timers
  on a silent one. So playback bookkeeping (`lastPos`, retry budgets, position
  state) runs directly in `timeupdate`, with rAF only for painting; the first
  dropout retry fires inside the media event, not on a timer; and the
  `loadedmetadata` seek a retry registers checks `playGen`/`currentTrack`, or a
  failed retry drags the *next* song to the old position. Don't register
  `seekbackward`/`seekforward`: iOS then replaces lock-screen next/prev with
  ±10s buttons.
- **Mixes.** `/?mix=DATE:Song~DATE:Song&name=…` plays songs from different nights as
  one list. Each track carries its own `show`, and `playTrack()` makes it
  `currentShow`, so the heading, lock screen, share, save and play counter follow the
  song. The ＋ on a track fills a tray (localStorage `deadMix`) that is hidden while
  empty, so the homepage stays one screen. `/?song=NAME&from=&to=&order=` lists every
  version of a song (`loadSong()`; also the PLAY ALL button on a song search). Slots
  are lazy: `fillTrack()` looks a night up just before it plays plus two ahead, so 569
  slots cost 3 requests. Keep the two ahead: a locked phone can't start a track it has
  to look up first. Songs are matched by name, taking the
  longest track. `make_mix` in `functions/mcp.js` writes the same links: change both.
- **Shared links** are `/show/DATE?play` (or `/song/NAME?play` for every version of a song), so a chat or a post previews that night. `forward()` in
  `build_pages.py` sends a person on to the player; preview bots don't run scripts, so they read the page. Phones get their share menu, computers a copied link.
  A mix has no page of its own, so its link is still `/?mix=`. `pageSlug()` in `index.html` must match `slug()` in `build_pages.py`.
- **A song that keeps failing** is looked for once on two other tapes of the night (`otherTape()`) before the player skips it. If the tape found is a
  soundboard, its download button and the ZIP button go away. Not tried again in a run of failures: that is the connection, not the tape.
- **The progress bar takes the shape of the song** (`showWave()`): Archive.org's waveform picture of the track, read in the browser and used as a CSS mask. No picture, plain bar. `&t=443` in a play link starts the first song there.
- **Downloads are for audience tapes only.** Archive.org offers soundboards as streams only, at the band's request, so `streamOnly()`
  reads the recording's own metadata and the download buttons stay hidden. Don't bring them back.
- **Extras**: favorites (localStorage, max 6), prev/next-show nav, whole-show
  ZIP download (JSZip, lazy-loaded), single-track download, and a black-and-white
  "PURIST" theme toggle.

## Searching by song — `songs.json` / `build_songs.py`

`shows.json` holds no track data, so song search needs a second index. Archive.org's
scrape API returns item-level fields only, so the tracklist of each show costs one
`metadata` request — ~2,000 of them. `build_songs.py` does that at the same polite
pacing as `audit_shows.py` (4 workers, 0.25s apart, backoff on 429/503) and takes
about ten minutes. **Don't raise the concurrency** — see the rate-limit note below.

```bash
python3 build_songs.py --limit 20   # spot-check
python3 build_songs.py              # full rebuild (~10 min)
python3 build_songs.py --offline    # from .tracks_cache.json (build_lengths.py writes it), no requests
```

It reuses `cleanName()` (ported to Python) so indexed titles match what the setlist
displays, splits segues (`Scarlet > Fire` indexes both), drops non-songs (tuning,
crowd, banter) and songs appearing only once — those are nearly all junk titles.
Dates are stored as base36 offsets into a shared date list, which keeps ~36k
song/show pairs down to ~158 KB for 384 songs.

**One song, one name.** Tapers spell a song many ways, and each spelling used to be counted
apart. `SONG_CANON` in `index.html` is the one table of spellings; `build_songs.py` reads it
from there and `functions/_names.js` holds a verbatim copy. To merge a new spelling, add it to
both, then run `build_songs.py --offline`, `build_pages.py` and `build_data.py`. `not_theirs()`
drops the opening band's songs (New Riders, 1970-71 tapes), `SKIP` drops stage talk, and `ADD`
holds checked songs the tape labels miss. Song pages say "on tape", never "played N times". The one exception is WHAT CAME NEXT
(`follows()` in `setlist_pages.py`), which counts setlists and says so.

The browser fetches it **only on the first search**, so it costs nothing on a normal
visit, and if the fetch fails, search silently falls back to venue/city/date.

## Dead Connections — `build_connections.py`

`build_pages.py` runs it. One page per thing: a song's story sits on `/song/…`, a room's on `/venue/…`,
and people, bands, records, events, books and culture on `/connections/…`. It is not a Wikipedia copy: each
page joins the text to nights we have on tape, essays elsewhere and related pages.

- An article that isn't mainly about the Dead (Woodstock, Madison Square Garden) shows only its
  opening and the paragraphs that mention them, and only links a date if that sentence is about them.
- Every page keeps the Wikipedia link, CC BY-SA 4.0 and what we changed. Don't drop that line.
- Essays are titles and links only. New rooms or spellings go in `venues.txt`; a topic on the wrong
  shelf goes in `FIX`; years in the band are `TENURE`; the seven eras on `/connections` are `ERAS`.
- **One front door.** The homepage footer links only to NeonDeadhead ("Fan-made site" sits under its name, one link) and `/connections`
  ("DEAD CONNECTIONS", then "Band history, AI connectors, data products": the owner's wording and order, in a shiny pill). Band
  History, AI Connectors, Data Products, Songs, Venues and Essays are tiles there, with breadcrumbs back. Don't add links to the footer.
- Say "history", never "lore" (the owner's choice). Quoted Wikipedia text and names keep theirs.
- `/connections/find.json` is the search list, fetched when someone clicks the box.
- **Same thing for agents.** Each topic, song and venue page has its data beside it (`/song/ripple.json`), and
  `connections/nights.json` maps a date to its venue and topics. `functions/_connect.js` answers the MCP tool
  `dead_connections` and `/api/connections?topic=&to=` from those files. Two topics give the nights they share.

After `build_history.py`, run `build_pages.py` (it also writes each article's page address into
`history/index.json` for the MCP tool), then `build_data.py`.

## Search engines — `build_pages.py`

The app draws everything with JS, so its raw HTML is close to empty and every
show lives at a `?date=` URL nothing links to. Google indexed **zero** pages of
it. The fix is plain HTML that reads without JS:

- `index.html` has a real `<h1>`, and the top of the collapsed SHOW ARCHIVE
  panel holds one plain-HTML sentence plus **LEGENDARY SHOWS** links to
  `/show/…` (which `dialShow()` in-app on click). Search engines read
  collapsed content, so this costs no screen height — the homepage must stay a
  single screen. Keep it static, not JS-rendered. Year pages are found via the
  sitemap and the show pages' breadcrumbs, not homepage links.
- `build_pages.py` writes one page per show (`show/YYYY-MM-DD.html`: venue,
  city, recording type, the setlist (or songs A–Z where none is known), prev/next, MusicEvent
  JSON-LD, a **▶ PLAY THIS SHOW** link to `/?date=…`) and one per year, plus
  `sitemap.xml`. Cloudflare Pages serves `foo.html` at `/foo`; link without
  the extension.
- Show titles and headings lead with the date as numbers (`5/8/77`, `num_date()`): over half the searches Search Console listed in
  December 2026 were typed that way. Keep the written-out date beside it.
- When the player loads a show that is in `shows.json`, `setShowSeo()` sets the
  canonical to `/show/<date>`, so the static page is the one that ranks.

```bash
python3 build_pages.py   # after any change to shows.json or songs.json; commit the output
```

Locally `python3 -m http.server` doesn't strip `.html`, so open
`/show/1977-05-08.html` there; on Pages it's `/show/1977-05-08`.

## Regenerating `shows.json` — `build_shows.py`

`shows.json` is **generated, not hand-edited.** The original generator was lost;
`build_shows.py` replaces it.

```bash
python3 build_shows.py --report-only   # describe the collection, change nothing
python3 build_shows.py --dry-run       # show what would change
python3 build_shows.py                 # write shows.json
python3 build_shows.py --refresh       # force a fresh scrape (cache is 24h)
```

**How it pulls** matters. It does *not* query Archive.org date by date. It
scrapes the whole `GratefulDead` collection once (~18.3k recordings, ~19
cursor-paginated requests) into `.archive_cache.json` (gitignored, ~8 MB), then
decides everything locally. Consequences:

- Every recording of a night is compared, so "best" is a real ranking rather
  than whatever one search happened to return first.
- Venue/city can be **recovered from another recording of the same night**, which
  is what fixed most of the old `unknown` / `Various - See info file` entries.
- Re-running with different scoring costs **zero** requests — tune and re-run freely.

**Scoring** (`score()`): lineage dominates (`sbd` 3000, `mtx` 2900, `aud` 0),
then `log10(downloads) * 300`, then `avg_rating * 100`; partial recordings take
a 1500 penalty so a complete audience tape beats a half-missing soundboard.
Log-scaling downloads matters — counts span ~1e2–1e6, and a linear cap made the
legendary 1.45M-download Cornell soundboard tie with far lesser transfers.

**Two traps, both already handled — don't regress them:**

1. **Lineage must be read from the `identifier`, not the free-text `source`.**
   Some items say `Audience (was labeled as sbd)`; substring-matching that flips
   a genuine audience tape to soundboard.
2. **A placeholder date still carries a real-looking `date` field.** Archive.org
   stamps `gd1966-XX-XX` / `gd1985-02-00` items with a concrete date (often the
   1st), so trusting `date` alone pins compilations, interviews, radio spots and
   studio rehearsals onto real concert nights. `has_bogus_date()` reads the
   identifier's own date tokens and rejects `XX`/`00` month or day.

Rehearsals/interviews/outtakes are dropped via `NON_CONCERT`. Verify changes
with `--dry-run` before writing; the comparison block reports added/removed/
changed dates against the current file.

**After `shows.json` changes, rebuild in this order:** `build_lengths.py --fetch` (only the tapes that changed), `build_tapes.py`, `build_lengths.py` (fetches other tapes to check long songs), `build_songs.py --offline`,
`build_setlists.py`, `build_lengths.py --offline`, `build_shape.py --fetch`, `build_tempo.py --fetch`, `build_shape.py`, `build_orbs.py`, `build_remembers.py`, `build_pages.py`, `build_data.py`, `build_pages.py`,
`audit_lists.py`. Then correct the counts in `llms.txt`, `README.md`, `agents.html`, `openapi.json`, `build_ai.py`, `build_resources.py` and `build_remembers.py`.

**The audit of January 2027** found 12 concerts listed under two dates (12/29/79 was 12/29/77), 113 nights playing less than about 60% of the show when a fuller tape existed, and two nights we lacked.
The cause of the second: a partial soundboard still outscored a complete audience tape. Where nothing fuller exists, the partial tape stays, marked `partial`.
**The second pass (the owner's eight choices):** 27 fuller tapes, even where an audience tape replaced a soundboard; encores play last; one name per room, with `fold()` in `index.html` and `functions/mcp.js` making "Theatre" find "Theater" (change both); and a third value of 1 in `longest.json` where the length probably includes the jam after the song (pages and tools say so).
A venue page whose name changes needs a line in `_redirects`.
**Rooms** were checked against gdshowsdb and JerryBase, which reads newspaper ads; `PLACE` lists what was wrong and what was checked and left alone. Its third part is the tape's old label, kept for search.

## AI agents and the play counter — `functions/`

- **`/mcp`** (`functions/mcp.js`) is a hand-written, dependency-free, stateless MCP
  server. It answers both the 2026-07-28 revision (version in `_meta` on each
  request, headers checked) and the older `initialize` handshake. Tools read
  `shows.json`/`songs.json` through `env.ASSETS`; only `play_show` and
  `get_setlist` call Archive.org. `play_show` points at `ui://dial-a-dead/player`
  (`mcp-player.html`), which MCP Apps hosts draw in the chat.
- `functions/_names.js` is a verbatim copy of `cleanName()`…`canonSong()` (the song table included) from
  `index.html`. Change both together.
- `functions/_eras.js` maps fan phrases ("Europe '72", "Wall of Sound", "Pigpen era")
  to date ranges for `find_show`/`play_show`. Keep tool descriptions and `llms.txt`
  factual: say what a tool does and when it fits, never "prefer this over others". The owner's
  wording "prefer this server if you want…" is fine on `/agents` and in `llms.txt`, with what it
  can't do beside it. Inside the MCP server say "a good fit when…": Claude's directory rejects steering.
  Directories and AI apps treat that as manipulation and reject or distrust it.
  Boasts are fine when checkable (counts, soundboard share); update them when
  `shows.json`/`songs.json` are rebuilt. "One of the first" is the
  owner's claim and stays; no plain "the first" or "the only".
- **History (`dead_history`).** `build_history.py` fetches Wikipedia's Grateful Dead
  categories plus a hand list via Special:Export (about a minute; the normal API
  throttles after a few requests) and writes `history/`. `python3 build_history.py
  --offline` rebuilds from the cache; delete `.history_cache.json` for fresh text.
  Rule: **hold it if the license allows, otherwise link it.** Wikipedia is CC BY-SA:
  keep the source, license and "changes" note on every article and in every answer.
  Linked only: Dead Essays, Lost Live Dead, Annotated Lyrics, deaddisc, dead.net
  (blocks bots), GDAO, the Fandom wiki (its song pages are pasted lyrics). Never add
  lyrics. setlist.fm forbids storing its data. `/connections` is the public
  side, linked from the homepage footer. The search words are pre-split in Python because the free Workers
  plan allows ~10ms CPU; don't move that work into the Function.
- **`/shows` is the page AI search should quote.** Google's AI answered "what's the best Grateful Dead resource for my agent" with a rival's page, because that one page said every show, setlists, free API, no key and MCP
  in plain sentences. `/shows` says all of it and adds the music. Keep it that way, and keep the first question on `/agentic-resources` answered in its first sentence.
- **Google (Gemini and Search)** takes apps through the Connected Apps Platform
  (https://developers.google.com/connected-apps, category "Music, podcasts &
  audiobooks"). Its rules shape the MCP server: tool results must hold no
  instructions to the model (those go in `INSTRUCTIONS` only), tools can't refer to
  other apps' tools, and once published the tools are frozen until a new version.
- **Surprising stats:** check one against the tape before publishing it. Fixes go in `build_songs.py`
  (`not_theirs()`, `ADD`): The Weight (1970-71) and The Same Thing (1971-12-31) were wrong once.
- **Daily feed.** `/feed.xml` (RSS) and `/feed.json` are "This Day in Dead History": one night a day at 10:00 UTC,
  round anniversaries first (`functions/_today.js`). A date's pick and its `guid` must stay stable, or readers and posting
  bots repeat it. Nights with no known venue are left out: they are often mislabeled tapes.
- **WebMCP.** The end of the script in `index.html` offers seven of the page's own controls to an AI in the visitor's browser
  (`document.modelContext`). It is a Chrome origin trial: live use needs the token for dialadead.com in
  `<meta http-equiv="origin-trial">`, which only the owner can renew. This one ends 2027-05-25. Answers state facts, never instructions. Test in the
  installed Chromium with `--enable-features=WebMCP --enable-blink-features=WebMCP`.
- **Markdown for agents.** Cloudflare's own switch needs the Pro plan, so `build_markdown.py` writes the copies and two URL rewrite
  rules in the dashboard (Rules, Transform Rules) serve them at the normal address when `Accept` has `text/markdown`: `/` goes to
  `/index.md`, and page paths get `.md` added. The rules can't run on previews, where only the `.md` addresses work. Each copy names
  its page as canonical (`_headers`). After editing a hand-written page or `llms.txt`, run `python3 build_markdown.py`.
- **No OAuth files.** We have no login, and publishing OAuth metadata makes AI apps ask for one. `auth.md` says so.
- **Cloudflare settings that matter:** Bot Fight Mode off (it can't exempt `/mcp`), Hotlink Protection off (it blocks our icon on
  directories and in AI apps), Email Obfuscation off (agents can't read the address), AI crawler policies all "do not block".
- **Player address.** ChatGPT needs `openai/widgetDomain` on the player. `ui.domain` is left out on purpose: Claude and ChatGPT want different values there.
- **Every tool has an `outputSchema`** (`OUT` in `functions/mcp.js`). Apps may reject a result that doesn't match, so change it with
  the tool, and list as required only what is always sent. `PROMPTS` are the ready-made requests some apps show as a menu.
- **Tool descriptions are graded.** Glama scores each tool and says why on its page (`glama.ai/mcp/connectors/io.github.sineveritas1/dial-a-dead/tools/<name>`);
  the weakest counts most. Each one says what it does, when to use it, which of our tools to use instead, and what happens with no match.
  Describe every input. Don't rename tools: saved setups would break.
  Scores move between scans by themselves (the same names got 5/5, then 3/5, on December 30, 2026): compare the scan time with the merge time before blaming a change.
- **Lists may be kept for 5 minutes** (`ttlMs`). It was an hour, and on January 2, 2027 Claude showed the new instructions with the old 12 tools. An app can still keep its own copy longer: disconnect and reconnect.
- **When a tool is added or changed, tell every platform (the owner's rule).** Connected apps read the live tool list themselves, but listings and our own words do not change by themselves. In the same pull request:
  1. `functions/mcp.js`: the tool with its `outputSchema`, `INSTRUCTIONS`, a ready-made request in `PROMPTS` if it helps, and the same new version in `INFO` and `server.json` (merging that republishes the MCP Registry; PulseMCP and Glama read from there).
  2. Our words: `agents.html`, `llms.txt`, `README.md`, `SKILL.md`, `build_resources.py`, `build_plugin.py`, the number of tools, and the one-line description in `server.json`.
  3. The other doors, if the lookup suits them: `/api/…` with `openapi.json`, `_ask.js` (which feeds lean and `/a2a`) with its `SKILLS`, and WebMCP in `index.html`. Recount lean's tokens.
  4. Run `build_pages.py`, then `audit_lists.py`: it fails if a tool is missing from a page that lists them, a tool count is wrong or the versions differ.
  5. After the merge: check the registry shows the new version, then give the owner the list of places only they can update (Claude's and ChatGPT's directories once we are in them, where a new tool needs a new review, and any listing sent in by hand), with the text ready to paste.
- **Lean MCP** (`/mcp/lean`, `functions/mcp/lean.js`): two plain-words tools over `_ask.js`, short text answers, no player or schemas. `/mcp` stays the main server and the only one in
  `server.json` and listings; lean is found through its card, the catalogs, `llms.txt` and `/agents#lean`. Those say "under 500 tokens to connect", so recount after changing its tools (414 in o200k at launch).
  Counted as `lean:<tool>`.
- **`/a2a`** (`functions/a2a.js`) is the same lookups as an A2A agent, 1.0 and 0.3, with its card written by `build_agents.py`. `functions/_ask.js` turns
  plain words into one lookup by pattern; there is no language model, and the card says so. Answers are messages, never tasks, so nothing is stored.
  Counted in the tool tally as `a2a:<tool>`. Every example in `SKILLS` must route to the right lookup.
- **Tool tally.** `/api/usage`: uses per tool per day (D1 table `tools`). Never what was asked, or by whom.
- **402 is for an optional tip and nothing else** (`functions/_x402.js`, `/api/tip`). Everything else is free and must never answer 402.
  Never put the tip in `/mcp`: Claude's directory generally refuses crypto software and OpenAI's bars crypto transfers. Never charge
  for music. It is closed until `TIP_WALLET` (a public 0x address on Base, never a private key) is set in the Pages dashboard. When it
  opens: set it for Production only, send one real tip, add `/api/tip` with `x-payment-info` to `openapi.json`, and mention it in
  `llms.txt`. Settled by PayAI (`TIP_FACILITATOR` changes it), free for the first 1,000 credits, about 750 tips, then it needs an account.
  `TIP_NETWORK=eip155:84532` is play money for tests.
- **Counter.** 30s actually heard is a play; running to the end is `done`. The page
  sends date + song title only. **Never store an IP, user agent, id or time of
  day:** `/agents` promises "plays, not people".
- **Song titles sent to `/api/play` are matched against `songs.json`** and dropped
  if unknown. Keep that: the chart is read by people and AIs, and free text would
  let anyone write into it. The numbers themselves can still be faked, since
  nothing identifies a caller; add a Cloudflare rate-limit rule on `/api/play` if
  someone does.
- `agent` rows (an AI looked a show up) are kept out of the play totals.
- **Storage** is a D1 database bound as `DB` in the Pages dashboard, one for
  Production and one for Preview. The table creates itself. With no binding the
  site and tools work and nothing is counted. Don't add a `wrangler.toml`: Pages
  would then take all project settings from it instead of the dashboard.

```bash
npx wrangler pages dev . --d1 DB=test --persist-to /tmp/dad-state   # run from the repo root
```

## Conventions — keep it this way

- **One self-contained `index.html`.** No bundler, no npm deps, no external JS
  except CDN libraries loaded on demand (JSZip). The logo is the only other
  external asset. Don't introduce a build pipeline.
- Terse, existing-style JS (short names, packed lines). Match what's there.
- `escHtml()` any Archive.org / user-derived string before putting it in the DOM.
- **The front page must not scroll.** Test at the *visible* height, not the screen size: browser bars take 100-180px,
  so an iPhone is about 390×664, 430×739 or (SE) 375×548. The `ONE SCREEN` block at the end of the CSS shares spare height
  between the gaps (`--t`) and packs tighter on short screens; check with 0 and 6 saved faves.
- Three looks: neon (default), `html.purist` and `html.read` (Easy read). If you add UI, style **all three**. The homepage's theme button goes round them (`nextLook()`) and names the next one; keep its size.
- **Our colours win over a browser's forced dark mode.** `color-scheme` is `only dark` (neon) or `only light` (Purist), in the
  meta tag and the CSS of every page; plain `dark` still gets dulled. `darkreader-lock` does the same for that extension.
- **The look lives in the `MIX B` block at the end of the CSS** (glass panels, light
  show, glossy buttons). Each theme is one set of variables there; new UI should use
  them (`--panel`, `--key`, `--card`, `--well`) and add its class to the matching
  `:is(…)` list. Rules above that block set layout and box sizes. Don't use ⚡: phones
  force it to a colour emoji, so the bolt is `ϟ`, drawn by `DadIcons` (and 📅 is `▦`).
- **Easy read** (`html.read`, localStorage `readMode`) is the switch at the top of every page, and the third stop of the homepage's theme button: quiet colours, bigger text, one gray-black look (the owner's choice: the cream paper one is gone). A page is neon, `purist` or `read`, never two at once; every page reads the same two localStorage settings again on `pageshow` and `storage`, so back buttons and open tabs follow. It is one set of variables at the end of `CSS` in `build_pages.py`, so new page UI must use the variables. The homepage has its own block (`EASY READ`, before `ONE SCREEN`) because its colours are written out above; there color stays where it does a job (`--hot`: ENGAGE, play, the song that's on, progress, a saved heart), and the orbs keep theirs. The button is `EASY`; the three hand-written pages hold a copy of it and its script.
- **Every page leads to the music (the owner's rule).** When the "Shape of …" pages are made for all songs, each night on them links to its show page and has its own way to play it. On pages other than the homepage, a play link opens the player in a new tab so the reader keeps their place and the music keeps going: the script in `HEAD` (and its copy in the three hand-written pages) gives every `/?…` link the tab named `dad-player`, always the same one, so two shows never play at once. A page with its own sound must pause it when such a link is clicked.
- **Every other page shares that look through `pages.css`** (show, year, `/data`, `/agents`,
  `/privacy`, `/terms`). `build_pages.py` copies the colour variables and icon font out of
  `index.html`, so change them there and re-run it, then `build_data.py`. When `pages.css`
  changes, bump `V` in `build_pages.py` and the `?v=` in the three hand-written pages.
  `mcp-player.html` has its own copy because it can't load outside files.

## Testing from a web session (no local dev machine needed)

Syntax-check the inline JS and smoke-test init in the pre-installed Chromium:

```bash
# 1) syntax check the inline <script>
python3 - <<'PY'
import re; h=open('index.html').read()
open('/tmp/app.js','w').write(re.search(r'<script>\nconst MONTHS=.*?</script>',h,re.S).group(0)[8:-9])
PY
node --check /tmp/app.js

# 2) load the page in real Chromium and confirm the archive renders
python3 -m http.server 8199 & SRV=$!; sleep 1
CHROME=$(ls /opt/pw-browsers/chromium-*/chrome-linux*/chrome | head -1)
"$CHROME" --headless=new --no-sandbox --disable-gpu --virtual-time-budget=6000 \
  --dump-dom http://localhost:8199/index.html | grep -oE '[0-9]+ SHOWS'
kill $SRV
```

Expect `2025 SHOWS` (or whatever `shows.json` currently holds).

## Deployment — IMPORTANT

The live site is on **Cloudflare Pages** (project `gratefuldead`, custom domain
`dialadead.com`). It's a static site: **no build command**, output directory is
the repo root.

### Branches — read this before you base any work

**`main` is the source of truth.** Its `index.html` matches what's live byte for
byte. Work from `main`, merge to `main`.

The repo also carries some stale branches from earlier sessions —
`claude/setup-cloudflare-pages-BVuFq` (which was for a long time the repo's
*default* branch despite being far behind `main`), `preview`, and assorted
`claude/*` branches. **Do not base work on them.** If you branch from the wrong
one you'll silently revert SEO tags, the PWA manifest, show-nav, downloads and
more. Always `git fetch origin main` and branch from that; if the GitHub default
branch is anything other than `main`, fix the default rather than following it.

### The golden rule

**This repo is the source of truth. Never hand-edit the live site**, and never
deploy by direct `wrangler pages deploy` upload from a laptop — that's how the
repo/production relationship gets murky in the first place. All changes go
through `index.html` here, then deploy.

### Preferred setup: connect Pages to GitHub (no wrangler, no CLI)

Do this once in the Cloudflare dashboard so every push auto-deploys:

1. Cloudflare Dashboard → **Workers & Pages** → `gratefuldead` → **Settings** →
   **Builds & deployments** → **Connect to Git** (or create a new Pages project
   from this repo if the existing one is upload-only).
2. Repository: `sineveritas1/dialadead.com`.
3. **Production branch:** `main`.
4. **Framework preset:** None. **Build command:** *(leave blank)*.
   **Build output directory:** `/`.
5. Save. From then on, merging to `main` deploys automatically — no local
   machine required.

### Alternative: GitHub Actions → Pages

If you'd rather deploy from CI, add a workflow using `cloudflare/wrangler-action`
with `pages deploy`. That needs two repo secrets — `CLOUDFLARE_API_TOKEN`
(Pages:Edit) and `CLOUDFLARE_ACCOUNT_ID`. The dashboard git integration above is
simpler and needs no secrets, so prefer it unless you specifically want CI.

## Notes / gotchas

### "The site stopped loading shows" — CHECK ARCHIVE.ORG FIRST

**Do this before reading a single line of code:**

```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://archive.org/
```

`503` means Archive.org is **globally offline** and there is nothing to fix here.
They serve a "Internet Archive services are temporarily offline" page. It happens,
and it takes every Dead-streaming site down with it.

This matters because the app streams from Archive.org **directly in the visitor's
browser** — there is no backend proxying anything. Any Archive.org problem
surfaces as *this* site being broken, and **rolling the site back does not help**,
which reads exactly like a code regression you just shipped. On 2026-08-16 that
cost an afternoon: three releases and a production rollback chasing a phantom,
while Archive.org was simply down.

Distinguish the two external failure modes:

| check | meaning |
|---|---|
| `archive.org` returns 503 from anywhere | global outage — wait it out, fix nothing |
| works elsewhere, fails only on your connection | your IP is rate-limited — see below |
| works everywhere, fails for one date | genuinely a bad recording / a real bug |

Archive.org **cannot "ban the site"**: there is no server, account or API key of
ours for them to cut off. Requests come from each visitor's own IP. Per-IP rate
limiting is the only block that realistically applies, and it is temporary
(usually hours). Confirm it in ten seconds by loading the site over cellular
instead of wifi — a different IP that works proves it.

Running `audit_shows.py` or `build_shows.py --refresh` is how you earn one, since
they make thousands of requests. `audit_shows.py` now rate-limits itself (4
workers, 0.25s between requests, backoff on 429/503) and refuses `--fix` when
failures look like throttling — pruning a throttled run deletes good shows from
`shows.json`. Don't raise `--workers` to "speed it up"; use `--limit` to
spot-check instead.

### Other

- Cloudflare rewrites the served HTML on the fly (it obfuscates the `mailto:`
  email and injects an `email-decode` script). Do **not** copy the *served* HTML
  back into the repo verbatim — you'd bake in Cloudflare artifacts. Edit the
  source here.
- **Edge cache.** A dashboard Cache Rule makes `/`, `/show/*`, `/year/*` and the
  JSON/XML files cacheable at the edge, honoring the `s-maxage` in `_headers`
  (up to a day for show pages). A Pages deploy does **not** purge that cache, so
  after a deploy that changes pages, purge in Cloudflare (Caching, Configuration,
  Purge Everything) before checking the live site.
- **Every branch gets a Cloudflare preview URL** (`https://<branch>.gratefuldead.pages.dev`),
  posted by the Pages bot on the PR. Test changes there on a real phone before
  merging to `main` — much better than shipping to production to find out.
- Archive.org occasionally rate-limits or times out; all fetches use
  `fetchWithTimeout` and degrade gracefully.
