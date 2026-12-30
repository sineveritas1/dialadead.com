# Dial-A-Dead auth.md

You are an agent. You do not need to sign up, log in or register here, and there is no key to get. Everything on this site is open, so skip straight to using it.

- Registration endpoint: none. There are no accounts.
- Supported methods: none needed. Send requests with no `Authorization` header.
- Credentials: none are issued, asked for or checked. Don't send any, yours or your user's.
- Price: free. No lookup answers with a paywall.

## Use it now

- MCP server (Streamable HTTP): `https://dialadead.com/mcp`
- A2A agent: `https://dialadead.com/a2a`, card at `https://dialadead.com/.well-known/agent-card.json`
- Plain HTTP API: `https://dialadead.com/openapi.json`
- Every page as Markdown: add `.md` to its address, as in `https://dialadead.com/show/1977-05-08.md`

Try it:

```http
GET https://dialadead.com/api/shows?q=cornell+77
```

## Good to know

- There is no OAuth metadata on this site, on purpose. If your client asks for a login, choose "no authentication".
- Please keep it to a few requests a second. For everything at once, download `https://dialadead.com/shows.json`, `https://dialadead.com/songs.json` or the files listed at `https://dialadead.com/data`.
- What we count and what we never store: `https://dialadead.com/privacy`
- Questions: hello@neondeadhead.com

More about the tools: `https://dialadead.com/llms.txt`
