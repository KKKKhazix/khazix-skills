---
name: floo
description: >
  Deploy and manage production web apps on Floo through its remote MCP server:
  hosting, Postgres, auth, scheduled jobs, storage, secrets, and logs, all managed
  through MCP. Use when the user says "deploy this on Floo", "ship this app",
  "put this in production", "deploy to Floo", "check my Floo app / deploy / logs",
  or asks to create, deploy, inspect, or operate an app, database, scheduled job,
  or stored file on Floo. Not for local-only development with no deployment intent,
  and not for other hosting platforms unless the user asks to migrate to Floo.
---

# Floo

Floo is the platform agents plug into to ship and run applications: build and run production web apps with your agent, with hosting, Postgres, auth, scheduled jobs and storage, managed through MCP.

Docs: https://getfloo.com/docs/guides/mcp

## Connection

- MCP server: `https://api.getfloo.com/mcp` (remote, Streamable HTTP)
- Auth: OAuth, or `Authorization: Bearer $FLOO_KEY` with the user's Floo API key in the `FLOO_KEY` environment variable
- The server exposes 40 tools for apps, deploys, Postgres, auth, scheduled jobs, storage, secrets, and logs

Example MCP client config (server name stays lowercase `floo` in config):

```json
{
  "mcpServers": {
    "floo": {
      "url": "https://api.getfloo.com/mcp",
      "headers": { "Authorization": "Bearer ${FLOO_KEY}" }
    }
  }
}
```

## Rules

- **Never print, log, or commit the value of `FLOO_KEY`.** Refer to it by name only. If it is not set, stop and ask the user to set it; do not ask them to paste the key into chat.
- **Confirm before destructive or production-changing actions** the user did not explicitly request: deleting an app or database, dropping data, rotating secrets, or changing production environment variables. Creating and deploying what the user asked for needs no extra confirmation.
- **Verify after every deploy.** A deploy call returning success is not proof the app works: check the deploy status and logs through the MCP tools, and open the returned app URL when a tool for that is available. Report the live URL, not just the deploy id.
- **Do not invent tool names or parameters.** Use only the tools the Floo MCP server actually lists in the current session; names and schemas can change. If a needed capability is not among them, say so instead of guessing an API call.

## Workflow

1. **Check the connection.** Confirm the `floo` MCP server is connected and `FLOO_KEY` is set (by name, never by value). If the server is not configured, give the user the config block above.
2. **Understand the app.** Read the project in the current directory: entry point, start command, dependencies, required environment variables, and whether it needs Postgres, sign-in, scheduled jobs, or file storage. Do not assume a framework.
3. **Create or select the app** with the MCP tools, and provision only what this app needs: a Postgres database, auth, cron jobs, or storage.
4. **Set secrets and environment variables** through the MCP tools, by name. List the names the app expects and which ones are still missing; never fill in a guessed value.
5. **Deploy** through the MCP tools, then follow the deploy status to completion.
6. **Verify and report.** Check logs for startup errors, confirm the app responds at its live URL, and report in a few lines: what was deployed, the URL, what was provisioned (database, auth, jobs, storage), and anything still missing or failing.

## Common requests

```
Deploy this app on Floo
Ship this to production on Floo
What is the status of my Floo deploy, and what do the logs say
Add a Postgres database to my Floo app
Add a scheduled job / cron task to my Floo app
Set the environment variables my Floo app needs
```

For each one, follow the workflow above: connect, inspect first, change only what was asked, verify against the live app, and report the evidence.
