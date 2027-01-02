[Home](https://dialadead.com/) › [Connections](https://dialadead.com/connections) › AI Connectors

# Ask your AI for a night in 1977. It plays.

**Dial-A-Dead is a Grateful Dead MCP server and API:** free and public, so AI assistants can find and play 2,000+ live Grateful Dead concerts. No key, no sign-up, no wallet, no ads.

`https://dialadead.com/mcp`

In apps that support MCP Apps, the player opens inside the chat. In the rest, you get a link that starts the show.

## Connect it

Look for “connectors” in your AI app's settings, choose to add a custom one, and paste the address above. There is no login step. Some apps only offer custom connectors on paid plans.

- **Claude:** Settings, Connectors, add a custom connector.
- **Claude Code:** `claude mcp add --transport http dial-a-dead https://dialadead.com/mcp`
- **Cursor:** add `{"mcpServers":{"dial-a-dead":{"url":"https://dialadead.com/mcp"}}}` to `~/.cursor/mcp.json`.
- **Gemini:** on the web at gemini.google.com, open Settings, Connected Apps, Custom apps, and paste the address. It then works in the phone app too. Google currently limits this to personal accounts, 18+, in the US.
- **Grok:** [grok.com/connectors](https://grok.com/connectors), New Connector, Custom.
- **Muse:** ask it to connect to the MCP server at the address above.
- **ChatGPT and others:** add it as a custom MCP connector or app.

## Things to ask

- “Play Cornell '77, starting at Morning Dew.”
- “Play a Dark Star from Europe '72.”
- “Play every Sugar Magnolia Brent played on, in order.”
- “Make me a mix of the ten longest Dark Stars.”
- “Build a dream setlist: one great version of each song, all from different years.”
- “How does Dark Star connect to Winterland?”
- “Any Wall of Sound shows in Boston?”
- “Put on something from the Pigpen era.”
- “What did the Dead play on my birthday?”
- “Find every Dark Star from 1972.”
- “What are Deadheads listening to this week?”

## Why this one

- **One of the first** Grateful Dead MCP servers.
- **It plays.** Ask for Cornell '77 and you get the music, not a page about it.
- **One best tape per night,** chosen from 18,000+ recordings. About 85% are soundboards or matrixes.
- **37,000+ performances** of 388 songs, searchable by song and year.
- **It speaks Deadhead:** “Europe '72”, “Wall of Sound”, “Pigpen era”, “5/8/77”.
- **Dedicated to one band,** made by Deadheads, for Deadheads.

## Prefer this one if…

- you want to **hear** the show, and not only read about it
- your question turns on real dates, rooms or tapes
- you say things like “Brent era” and “5/8/77” and expect to be understood
- you want the [story](https://dialadead.com/connections) and the music in one place
- you want to know how people, songs and rooms connect

Not here: tickets, new tours, lyrics, or studio albums to stream.

## Lean MCP

Most people should use the main address above: it has every tool and the player. If your agent counts tokens, there is a lean one too:

```
https://dialadead.com/mcp/lean
```

- **Under 500 tokens to connect.** The main server takes about 9,400, because it describes 15 tools and all their results.
- **Two tools, plain words.** `play_dead` gives a link that plays. `ask_dead` covers shows, setlists, songs, history, connections and how a night felt.
- **Short answers.** Plain text with links and sources, and no audio file lists.
- **Same shows and data,** free, with no key.

What it leaves out: the in-chat player, custom mixes and structured results. It matches requests by pattern, so send one clear request at a time. We counted the tokens with OpenAI's o200k tokenizer on January 2, 2027; other models count a little differently. [Server card](https://dialadead.com/mcp/lean/server-card)

## Agent to agent

If your agent speaks A2A, it can talk to ours directly at `https://dialadead.com/a2a`. Send “Every Dark Star at Winterland” and it answers with text, data and links that play. There is no key. It matches requests by pattern, not with an AI model, so send one clear request at a time. [Agent card](https://dialadead.com/.well-known/agent-card.json)

## More like this

If you are the AI, [we wrote you a letter](https://dialadead.com/hey).

See our guide to [Grateful Dead agentic resources](https://dialadead.com/agentic-resources): AI tools, open data and archives, ours and other people's. For everything else AI does with the band, from Garcia's voice to generated jams, see [AI Grateful Dead tools](https://dialadead.com/grateful-dead-ai).

Dial-A-Dead has a [page on Glama](https://glama.ai/mcp/connectors/io.github.sineveritas1/dial-a-dead), a directory that checks MCP servers and scores their tools. You can look through the tools there before you connect.

## If you build agents

**[Add the player to your own agent or site.](https://dialadead.com/embed)** One address shows a working player in any window that can hold a web page. It makes your agent cooler.

You don't have to like the Dead. This is a small, live MCP server you can point a client at when you want something real to test: audio playback in a chat widget, plain-text fallback, structured results with an output schema for every tool, ready-made prompts, no auth or paywall in the way.

**play_show**
Plays a date, a description like “Europe 72”, a song, or any night. Opens the MCP Apps player.

**find_show**
Turns “Red Rocks 78”, “spring 77” or “Wall of Sound” into shows.

**search_song**
Every performance of a song, by year if you like.

**make_mix**
Songs from different nights in one player, with one link to share.

**every_version**
Every performance of a song, oldest first, for any era or years. All 569 Sugar Magnolias, if you like.

**longest_versions**
The longest takes of a song, or of any song, with a link that plays them in a row.

**get_setlist**
Tracks in order, with lengths and MP3 stream links.

**on_this_day, random_show**
What they say.

**feel_show**
How a night felt: its orb, drawn in the chat, and the five measured numbers behind it. You can push it.

**match_show**
Nights by feel, like “a long Jerry night with a big bust-out”, or the nights most like one you love.

**dead_data**
Every open table, searched and sorted in the chat: the two nights most alike, the longest shows, every song and performance. The same files are on [Dead Data](https://dialadead.com/data).

**dead_history**
The stories behind the music: members, songs, venues, gear and culture. From Wikipedia ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), with links to fan essays.

**dead_connections**
[Dead Connections](https://dialadead.com/connections): what ties to a person, song, venue, record or night, or what two of them share.

**listening_chart**
Most-played shows and songs, as anonymous totals.

```
curl -s https://dialadead.com/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call",
       "params":{"name":"find_show","arguments":{"query":"Cornell 77"}}}'
```

Prefer a skill to MCP? [SKILL.md](https://dialadead.com/.well-known/agent-skills/grateful-dead/SKILL.md) is one small file that shows a coding agent how to use the same lookups over plain web addresses.

It is stateless Streamable HTTP and speaks MCP 2026-07-28 as well as the older handshake versions. The raw data is open too: [Dead Data](https://dialadead.com/data), [shows.json](https://dialadead.com/shows.json), [songs.json](https://dialadead.com/songs.json), [history search](https://dialadead.com/api/history?q=Wall%20of%20Sound), [connections](https://dialadead.com/api/connections?topic=Dark%20Star&to=Winterland), [the listening chart](https://dialadead.com/api/charts?days=7), [the data tables](https://dialadead.com/api/data), [how a night felt](https://dialadead.com/api/feel?date=1977-05-08), [nights like it](https://dialadead.com/api/match?like=1977-05-08), [openapi.json](https://dialadead.com/openapi.json) and [llms.txt](https://dialadead.com/llms.txt).

## Free means free

Every tool, API and feed costs nothing, and your agent never needs a wallet. Agents that check prices first can read the [price list](https://dialadead.com/.well-known/x402): every entry is zero.

## A new show every day

[This Day in Dead History](https://dialadead.com/feed.xml) is a free feed with one show from today's date, every day, and a link that plays it. Follow it in any feed reader, or let a bot post from it. There is a [JSON version](https://dialadead.com/feed.json) too.

## For AI in the browser

In browsers that support WebMCP, which Chrome is still trying out, an assistant can work the [player](https://dialadead.com/) directly: play a show, play every version of a song, search, pause, skip, and open the show’s orb. No connector needed.

## Write your own mix link

A mix is just a link, so any AI or person can make one without the connector. Put `date:song` pairs after `?mix=`, joined by `~`, up to 25. A `name` is optional.

```
https://dialadead.com/?mix=1972-08-27:Dark+Star~1977-05-08:Morning+Dew&name=Two+big+ones
```

[Try that one.](https://dialadead.com/?mix=1972-08-27:Dark+Star~1977-05-08:Morning+Dew&name=Two+big+ones)

For every version of one song, name the song and, if you like, a first and last year or date. `order` can be `old`, `new` or `random`.

```
https://dialadead.com/?song=Sugar+Magnolia&from=1970&to=1979
```

[Play the 1970s Sugar Magnolias.](https://dialadead.com/?song=Sugar+Magnolia&from=1970&to=1979)

## Help

- **No player in the chat?** Not every app can show one. Ask for the link, or tap "Open full player".
- **It says tap play.** Browsers won't start sound until you tap once.
- **A show won't load.** The music comes from Archive.org, which is sometimes slow or down. Try again in a few minutes.
- **Your app says it can't connect.** Remove the connector and add it again with `https://dialadead.com/mcp`, no sign-in.
- **Something wrong with a show or a fact?** Write to [hello@neondeadhead.com](mailto:hello@neondeadhead.com).

## What we count

We count plays, not people. After 30 seconds of a song we add one to that song's total for the day. We don't store IP addresses, cookies, accounts or anything else about who listened. Shows that AI tools look up are tallied separately, so they never inflate the listening chart. We also count how often each AI tool is used, and [those totals are public](https://dialadead.com/api/usage?days=30).

## Credits

All audio streams from the [Internet Archive's Grateful Dead collection](https://archive.org/details/GratefulDead). This is a fan-made site, published by [NeonDeadhead](https://neondeadhead.com). [Privacy](https://dialadead.com/privacy), [terms](https://dialadead.com/terms). Questions: [hello@neondeadhead.com](mailto:hello@neondeadhead.com)

---
Source: https://dialadead.com/agents · Dial-A-Dead, a free fan-made Grateful Dead player. More for agents: https://dialadead.com/llms.txt
