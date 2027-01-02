---
name: grateful-dead
description: Find, play and connect Grateful Dead concerts, 1965-1995. Use when someone wants to hear a show, find every version of a song, check a date or venue, or see how people, songs, rooms and records tie together. Free, with no key and no wallet.
---

# Grateful Dead shows and connections, from Dial-A-Dead

Connect the MCP server at `https://dialadead.com/mcp` (Streamable HTTP, no login) if you can. If not, use plain web requests.

| The person wants | MCP tool | Plain web |
| --- | --- | --- |
| To hear a show | `play_show` | link to `https://dialadead.com/?date=1977-05-08` |
| A show by place, tour or era | `find_show` | `https://dialadead.com/shows.json` |
| Every version of a song | `every_version` | link to `https://dialadead.com/?song=Dark+Star` |
| What ties to a person, song, venue, record or night | `dead_connections` | `https://dialadead.com/api/connections?topic=Owsley+Stanley` |
| What two things share | `dead_connections` with `to` | `https://dialadead.com/api/connections?topic=Dark+Star&to=Winterland` |
| How a night felt | `feel_show` | `https://dialadead.com/api/feel?date=1977-05-08` |
| Nights by feel, or like one they love | `match_show` | `https://dialadead.com/api/match?like=1977-05-08` or `?show=long&singer=jerry&comeback=big` |
| Questions across every show | `dead_data` | `https://dialadead.com/api/data?table=closest_nights` (leave out `table` for the list) |
| History | `dead_history` | `https://dialadead.com/api/history?q=Wall+of+Sound` |

- Counts are nights that survive on tape, not every time a song was played.
- History text is from Wikipedia under CC BY-SA 4.0. Name the source each answer gives.
- There are no lyrics, tickets or new tours here.
- Full list: `https://dialadead.com/llms.txt`
