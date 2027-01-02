# DIAL·A·DEAD

**One of the first attempts at providing equal access to humans and AI agents to data
and free resources about the Grateful Dead.**

So much of this band's story is already free: tapes on Archive.org, articles on Wikipedia, decades
of essays by fans and researchers. It's scattered, and hard to move through. Dial-A-Dead ties it
together. Every date, song, room and person links to the others, and nearly all of it leads to a
show you can play. No account, no ads, no key.

### [▶ Open dialadead.com](https://dialadead.com)

Looking for tools your AI can use? See [Grateful Dead agentic resources](https://dialadead.com/agentic-resources).

## What's gathered here

| | |
|---|---|
| **Shows** | 2,025 nights, 1965–1995, each with one best tape picked from 18,000+ recordings. Every other tape of the night is a tap away |
| **Songs** | [386 songs](https://dialadead.com/songs) and 37,000+ performances: every date, by year, the longest versions |
| **Rooms** | [Every venue](https://dialadead.com/venues) with a surviving tape, by state and country |
| **History** | [Dead Connections](https://dialadead.com/connections): 594 Wikipedia articles on the people, records, gear and culture, joined to the nights they mention |
| **Essays** | [2,980 articles](https://dialadead.com/connections/essays) by independent researchers, sorted by year and linked to their own sites |
| **Data** | [Charts and CSV downloads](https://dialadead.com/data) of shows, songs and performances, free to reuse under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with credit |

## Explore it by hand

Dial any date and hit ENGAGE. Search by song, venue or city. Follow a song through thirty years, or a
person to the nights they played. Build a mix from different shows and share it with one link.

## Explore it with AI

| | |
|---|---|
| **MCP server** | `https://dialadead.com/mcp`: finds and plays shows inside AI chats. [How to connect](https://dialadead.com/agents) |
| **How a night felt** | `https://dialadead.com/api/match?like=1977-05-08`: nights that measured most like one you love, or by feel (`show=long&singer=jerry`). In MCP: `feel_show` and `match_show` |
| **Lean MCP** | `https://dialadead.com/mcp/lean`: the same lookups in two tools, under 500 tokens to connect. [Details](https://dialadead.com/agents#lean) |
| **A2A agent** | `https://dialadead.com/a2a`: other agents ask in plain words. [Agent card](https://dialadead.com/.well-known/agent-card.json) |
| **Open API** | Shows, setlists, songs, history and connections as JSON. [openapi.json](https://dialadead.com/openapi.json) |
| **For models that browse** | [llms.txt](https://dialadead.com/llms.txt), plus WebMCP tools in browsers that support it |
| **Daily feed** | [This Day in Dead History](https://dialadead.com/feed.xml), as RSS or JSON |

Try: "Play Cornell '77." "Every Dark Star at Winterland." "What connects Pigpen and the Fillmore East?"

## Why "Dial-A-Dead"?

Before the web, Deadheads picked up a phone. From the 1970s the band ran hotlines with recorded tour
dates and ticket news, 415-457-6388 out west and 201-744-7700 back east, usually in the voice of
Eileen Law. We heard the name somewhere along the way, and it stuck.
[Read the story](https://dialadead.com/connections/grateful-dead-hotline)

## In the player

- **Dial a date** — type MM / DD / YYYY and hit ENGAGE.
- **Every recording** — pick from all soundboards, matrixes, and audience tapes
  Archive.org has for that night, in a dropdown.
- **Lockscreen playback** — the current song title shows in your phone's
  notification/lockscreen, and playback keeps going with the screen off.
- **Browse & search** the full ~2,000-show archive by year, venue, or city.
- **Save favorites**, jump to the previous/next show, and download
  audience tapes by the track or as a ZIP. Soundboards are streaming only, at the band's request.
- **RANDOM** — feeling lucky? Let it pick a night for you.
- Installable as a PWA. Three looks: neon, black-and-white "purist" and a quiet easy-read one.

## Where it all comes from

The music streams from the [Internet Archive](https://archive.org/details/GratefulDead), and exists because
tapers recorded it and shared it. History text is from Wikipedia under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), credited on each page. Essays are listed and
linked, never copied. Fan-made by [NeonDeadhead](https://neondeadhead.com), and not affiliated with the band.

## Tech

One self-contained `index.html` — hand-written HTML/CSS/vanilla JS, no build
step. `shows.json` is the show index; everything else is fetched live from
Archive.org. Hosted on Cloudflare Pages.

See [`CLAUDE.md`](./CLAUDE.md) for architecture, conventions, and deployment.

Feedback welcome → hello@neondeadhead.com · [neondeadhead.com](https://neondeadhead.com)
