# Install the product skills from the server

The MCP server publishes every product skill at its host root, without authentication. Replace `<host>` with the server's host. The user edits their own client configuration; give them the snippet and do not edit it yourself.

**OpenCode.** The user adds the catalog URL to the `skills` list in their OpenCode configuration (older releases take `{"skills":{"urls":[...]}}`):

```json
{
  "skills": ["https://<host>/.well-known/skills/"]
}
```

OpenCode reads `https://<host>/.well-known/skills/index.json` and fetches each skill's files. It refetches a skill on its next skill scan after the index `version` changes; it does not poll.

**Any other client.** The user downloads `https://<host>/.well-known/skills/all.zip` and unzips it into the client's skills directory, for example `~/.agents/skills`.

**Done when** the client lists the skills in the delegation table of `SKILL.md`.
