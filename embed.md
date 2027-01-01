[Home](https://dialadead.com/) › [Connections](https://dialadead.com/connections) › Add the Player

# Add it to your site or your agent

**It makes your agent cooler.** This is a free Grateful Dead player you can drop into a website, a blog post or an AI chat. Pick a night, copy the code, paste it in.

## Pick a night

Shown here: Cornell 77

May 8, 1977, Barton Hall, Cornell University

## For your site

Paste this where you want the player. The second line is a credit. It helps people find us, but it’s yours to keep, change or drop.

```
<iframe src="https://dialadead.com/player?date=1977-05-08" width="100%" height="460" style="border:0;border-radius:18px;max-width:640px" loading="lazy" allow="autoplay" title="Grateful Dead player"></iframe>
<p>Played by <a href="https://dialadead.com">Dial-A-Dead</a></p>
```

**Using WordPress, Carrd, Squarespace or Wix?** Look for a block called Custom HTML, Embed or Code. Some plans don’t include one.

**Does your site turn links into players?** Every show page, such as `https://dialadead.com/show/1977-05-08`, supports oEmbed. Tools that look for it can make the player from the link alone. The address is `https://dialadead.com/api/oembed`.

## For your agent

There are three ways, from least work to most control.

### 1. Connect our MCP server

Use `https://dialadead.com/mcp`. In apps that support MCP Apps, the player opens in the chat by itself. [How to connect](https://dialadead.com/agents)

### 2. Tell your agent how

If your agent can read web addresses and show a page in a frame, add this to its instructions.

```
You can play Grateful Dead concerts. To find a night, GET https://dialadead.com/api/shows?limit=3&q=WORDS, where WORDS is a date, venue, city, tour or era. To play it, show https://dialadead.com/player?date=YYYY-MM-DD in an iframe, or give https://dialadead.com/show/YYYY-MM-DD as a link. Add &song=NAME to start on a song.
```

### 3. Build it into your chat

This finds a night from everyday words and puts the player in your own window.

```
const q = encodeURIComponent('Cornell 77');            // what the person asked for
const { shows } = await (await fetch('https://dialadead.com/api/shows?limit=1&q=' + q)).json();
if (shows?.length) {
  const f = document.createElement('iframe');
  f.src = 'https://dialadead.com/player?date=' + shows[0].date;
  f.title = 'Grateful Dead player';
  f.allow = 'autoplay';
  f.style.cssText = 'width:100%;height:460px;border:0;border-radius:18px';
  document.querySelector('#chat').append(f);             // your chat window
}
```

## What you can change

**date**
`1977-05-08`, or `today` for a show from this date in Dead history. It changes every day at 10:00 UTC.

**song**
Starts on that song, such as `song=Morning+Dew`.

**look**
`light` for pale pages. Leave it out for neon.

**list**
`0` hides the song list. A height of 200 fits well then.

## Good to know

### Is it free?

Yes. There is no key, account, fee or ad, for your site or for your visitors.

### Where does the music come from?

The Internet Archive’s Grateful Dead collection. It streams from there, and the player has no download button. The band has long allowed fans to share these tapes as long as nobody sells them, so please don’t put the player behind a paywall.

### Does it track my visitors?

No cookies and no ids. After 30 seconds of a song it adds one to that song’s total for the day, the same as on our own site. The sound comes straight from Archive.org, so their servers see the request.

### Will it play by itself?

No. It waits for a tap, because browsers block sound until then and because surprise music is rude.

Built something with it? We’d love to see it: [hello@neondeadhead.com](mailto:hello@neondeadhead.com).

---
Source: https://dialadead.com/embed · Dial-A-Dead, a free fan-made Grateful Dead player. More for agents: https://dialadead.com/llms.txt
