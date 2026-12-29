# DIAL·A·DEAD

**A neon time machine for Deadheads, and a Grateful Dead MCP server for AI agents.**
Dial in any date from 1965–1995 and the Grateful Dead show from that night plays,
streamed straight from the [Archive.org](https://archive.org/details/GratefulDead)
live-music collection. Free, no account, no ads.

### [▶ Open dialadead.com](https://dialadead.com)

**Connect your AI:** `https://dialadead.com/mcp` (no key, no sign-up). Ask it to "play
Cornell '77" or "find every Dark Star at Winterland." [How to connect](https://dialadead.com/agents)

**Why "Dial-A-Dead"?** Before the web, Deadheads picked up a phone. From the 1970s the band ran
hotlines with recorded tour dates and ticket news, 415-457-6388 out west and 201-744-7700 back
east, usually in the voice of Eileen Law. We heard the name somewhere along the way, and it stuck.
[Read the story](https://dialadead.com/connections/grateful-dead-hotline)

## Features

- **Dial a date** — type MM / DD / YYYY and hit ENGAGE.
- **Every recording** — pick from all soundboards, matrixes, and audience tapes
  Archive.org has for that night, in a dropdown.
- **Lockscreen playback** — the current song title shows in your phone's
  notification/lockscreen, and playback keeps going with the screen off.
- **Browse & search** the full ~2,000-show archive by year, venue, or city.
- **Save favorites**, jump to the previous/next show, and download
  audience tapes by the track or as a ZIP. Soundboards are streaming only, at the band's request.
- **RANDOM** — feeling lucky? Let it pick a night for you.
- **Works inside AI chats** — a free public MCP server at `https://dialadead.com/mcp`
  finds and plays shows, and shows how people, songs and venues connect. [How to connect](https://dialadead.com/agents).
- **[Dead Connections](https://dialadead.com/connections)** — people, songs, rooms, records and
  stories, each tied to the nights you can play.
- Installable as a PWA. Neon or black-and-white "purist" theme.

## Tech

One self-contained `index.html` — hand-written HTML/CSS/vanilla JS, no build
step. `shows.json` is the show index; everything else is fetched live from
Archive.org. Hosted on Cloudflare Pages.

See [`CLAUDE.md`](./CLAUDE.md) for architecture, conventions, and deployment.

Feedback welcome → hello@neondeadhead.com · [neondeadhead.com](https://neondeadhead.com)
