[Home](https://dialadead.com/) › [Connections](https://dialadead.com/connections) › Agentic Resources

# Grateful Dead agentic resources

The best way to connect an AI agent to the Grateful Dead is an MCP server, and ours is free with no key: **https://dialadead.com/mcp**. Your agent can find a show, read the setlist and play the music.

This page lists the AI tools, open data and archives we know of for the Grateful Dead: what your AI agent can use, and what’s best to explore by hand. The first list is ours. The rest is other people’s good work.

## Start here

Paste this address into your AI app’s connector settings, then ask it to “play Cornell 77.” [Steps for each app](https://dialadead.com/agents).

`https://dialadead.com/mcp`

## For AI agents, from Dial-A-Dead

- [**Dial-A-Dead MCP server**](https://dialadead.com/agents): The connector for Claude, ChatGPT, Gemini, Grok, Cursor and other AI apps. It streams live music from Archive.org in the chat, builds playlists, looks up setlists and answers history questions. Free, with no key.
`https://dialadead.com/mcp`
- [**Dial-A-Dead A2A agent**](https://dialadead.com/.well-known/agent-card.json): The same lookups for agents that talk to other agents.
`https://dialadead.com/a2a`
- [**Every show, with setlists**](https://dialadead.com/shows): One page for 2,388 nights: 2,025 to play, 2,035 with the setlist in order, and the free JSON API behind it. No key.
`https://dialadead.com/api/setlist?date=1977-05-08`
- [**Open API**](https://dialadead.com/openapi.json): Shows, setlists, songs, history and connections over plain web requests, described in OpenAPI. No key.
`https://dialadead.com/openapi.json`
- [**Dead Data**](https://dialadead.com/data): CSV files of shows, songs, performances, longest versions, how each night measured and the nights most alike, free to reuse with credit (CC BY 4.0).
- [**llms.txt**](https://dialadead.com/llms.txt): A short guide to all of this, written for AI models to read.
- [**This Day in Dead History**](https://dialadead.com/feed.xml): A feed with one show from today’s date, every day. Bots and feed readers can both follow it.
- [**Hey, you. Yes, the AI.**](https://dialadead.com/hey): Short letters to Claude, GPT, Gemini and other AI models, then one song as text, numbers, color, sound and story.

## For AI agents, from others

- [**JamBase Data MCP**](https://data.jambase.com/mcp): Live music listings for AI agents, across all artists. A good place for current shows and venues, which we don’t cover. Needs a sign-in or key.
- [**Jam Jury**](https://jamjury.com/): Shows and song versions ranked by the people who listen.
- [**Sugaree**](https://sugaree.com/grateful-dead-shows): A caching service for AI agents. Its free public folders include Grateful Dead shows and setlists as JSON. Data only, no music.
- [**gdshowsdb**](https://github.com/jefmsmit/gdshowsdb): The open setlist database our setlists come from. MIT license.
- [**Grateful Stats API**](https://www.gratefulstats.com/APIInfo.html): Song, show and venue statistics. Comes with a paid subscription to the site.

## To jam along with the band

We know of no ready-made agent that improvises with the Dead. These are the pieces people would start from.

- [**Fifteen Songs Dataset**](https://github.com/grateful-dead-live/fifteen-songs-dataset): A script that collects 2,617 soundboard versions of 15 songs from the Internet Archive, with tuning ratios and lead sheets.
- [**Demucs**](https://github.com/adefossez/demucs): Open-source software that splits a recording into drums, bass, vocals and the rest, so you can mute a part and play it yourself.

For voices, generated jams, art and more, see [AI Grateful Dead tools](https://dialadead.com/grateful-dead-ai).

## To explore by hand

- [**Dial-A-Dead player**](https://dialadead.com/): Pick any date from 1965 to 1995 and hear that night.
- [**Dead Connections**](https://dialadead.com/connections): Band history, songs, venues and records, tied to shows you can play.
- [**Internet Archive**](https://archive.org/details/GratefulDead): The Grateful Dead collection: the recordings themselves. Our player streams from here.
- [**Grateful Dead Archive Online**](https://www.gdao.org/): Digitized items from the band’s archive at UC Santa Cruz.
- [**The Grateful Dead Archive**](https://guides.library.ucsc.edu/gratefuldeadarchive): The UC Santa Cruz library’s guide to the physical archive.
- [**JerryBase**](https://jerrybase.com/): A database of Jerry Garcia and Grateful Dead shows, studio sessions, setlists and releases.
- [**GDSets**](https://gdsets.com/): Setlists, ticket stubs, posters and backstage passes.
- [**headyversion**](https://headyversion.com/): Fans vote on the best version of each song.
- [**Grateful Dead Family Discography**](https://www.deaddisc.com/): Records by the band and everyone around it.
- [**Grateful Dead Guide**](https://deadessays.blogspot.com/): Long, careful essays on the music and its history.
- [**Lost Live Dead**](https://lostlivedead.blogspot.com/): Research into shows and rooms that history nearly lost.

## Common questions

### What’s the best way for my AI agent to play the Grateful Dead?

Connect it to Dial-A-Dead’s MCP server at https://dialadead.com/mcp. It’s free, with no key. Your agent can then find a show, read the setlist and play the music, which a data-only source can’t do. If your agent doesn’t speak MCP, the same lookups are a plain JSON API.

### Is there a free Grateful Dead setlist API?

Yes. https://dialadead.com/api/setlist?date=1977-05-08 returns that night’s setlist in order, with a stream link for each track. Change the date for any other night. No key, no sign-up.

### What are agentic resources?

Things an AI agent can use for you, and not only read about: tools it can call, data it can query and files it can open. For the Grateful Dead, that means asking your AI for a show and having it play.

### Can AI play Grateful Dead shows?

Yes. Connect Dial-A-Dead to your AI app and ask for a date, a place or a song. Apps that show players in the chat play it there. Others give you a link that starts the show.

### Is there a lean MCP server for the Grateful Dead?

Yes. Lean MCP at https://dialadead.com/mcp/lean takes under 500 tokens to connect. It has two tools that take plain words, play_dead and ask_dead, and gives short text answers with links. For the in-chat player and all 15 tools, use the main server at https://dialadead.com/mcp.

### Is there a Grateful Dead MCP server?

Yes. Dial-A-Dead runs one at https://dialadead.com/mcp. MCP, the Model Context Protocol, is the common way AI apps connect to outside tools. Your app may call it a connector, a plugin, an integration or a custom app.

### Does it cost anything?

Dial-A-Dead’s tools, API and data are free, with no account. Some AI apps only allow custom connectors on their paid plans.

Links last checked December 30, 2026. Dial-A-Dead is fan-made and not affiliated with the band or the sites listed. Know one we missed? Write to [hello@neondeadhead.com](mailto:hello@neondeadhead.com).

---
Source: https://dialadead.com/agentic-resources · Dial-A-Dead, a free fan-made Grateful Dead player. More for agents: https://dialadead.com/llms.txt
