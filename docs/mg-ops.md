# mg-ops: ask an ops agent over Slack

`mg-ops ask <lari|nic|ava> "<request>"` posts one request in the agent's Slack channel, waits in that thread and prints the final answer. It never resends and never falls back to SSH.

```sh
mg-ops ask lari "<request>"                      # --project optional
mg-ops ask ava --project <label> "<request>"     # --project required, allowlisted
mg-ops ask nic --project <label> --json "<request>"
```

## Protocol

- Request: `<@agent> [mg-ops ask-<target> <id>] <request>`, then `project: <label>` on its own line when given. `<id>` is a new 32-digit hex ID for every request.
- Answer: one message in the same thread that starts with `[mg-ops final <id>]`, at least one space or newline, then the answer.
- An answer counts only if the user ID, bot ID, thread and request ID all match. Anything before the marker, no whitespace after it, or an empty answer is ignored. With several valid answers the earliest one wins.

| Exit | Meaning | What to do |
| --- | --- | --- |
| 0 | Answer printed | |
| 1 | Refused or failed. The error says `outcome unknown` if the request had already been posted | Fix the cause; if the outcome is unknown, treat it as 2 |
| 2 | Timeout: posted, no valid answer. Also invalid arguments (`mg-ops: invalid arguments`, nothing posted) | Reconcile |
| 3 | Unknown: the request may have reached Slack | Reconcile |

**Reconcile:** open the thread (`channel_id`, `thread_ts`; after exit 3 search the channel for `request_id`) and check whether the agent already did the work. Only then, and only if the user authorizes it, resend by hand or use SSH by hand.

## Configuration

`~/.config/mg-ops/slack.env`, mode 0600, never in a repo. One workspace and one sender bot for every target. Each target has its own agent, bot and channel; a value shared by two targets is refused before anything is posted.

```ini
MG_OPS_SLACK_BOT_TOKEN=xoxb-...
MG_OPS_SLACK_SENDER_USER_ID=U...
MG_OPS_SLACK_WORKSPACE_ID=T...
# Lari (CHANNEL_ID is Lari's channel)
MG_OPS_SLACK_CHANNEL_ID=C...
MG_OPS_SLACK_LARI_USER_ID=U...
MG_OPS_SLACK_LARI_BOT_ID=B...
# Nic; the same four keys with AVA for Ava
MG_OPS_SLACK_NIC_CHANNEL_ID=C...
MG_OPS_SLACK_NIC_USER_ID=U...
MG_OPS_SLACK_NIC_BOT_ID=B...
MG_OPS_SLACK_NIC_PROJECTS=<label>,<label>
```

Only the keys of the target you ask are required, so a host without the Nic or Ava keys keeps working with Lari. `PROJECTS` keeps organizations apart: list only the projects that agent owns.

## Prerequisites on the Hermes side

`mg-ops` cannot check these: when one is missing the request is posted and times out. Each is per profile (`default` for Nic, `avascot` for Ava) and needs no Hermes core change beyond the thread-scoped loop guard already in use for Lari.

1. The sender bot is a member of the agent's channel. The channel must be public: the sender has `channels:history`, not `groups:history`.
2. The agent's Slack settings accept the sender: its user ID in `SLACK_ALLOWED_USERS`, `allow_bots: mentions`, and the channel in `allowed_channels` if that list is set.
3. The channel's entry in `channel_prompts` carries the protocol. Append to the existing prompt, never replace it:

   > mg-ops protocol, only for sender `<sender user ID>`. A message with `[mg-ops ask-<target> <id>]` (32 hex digits) is a request: do it and answer once in the thread, starting with `[mg-ops final <id>]` and the same ID. No interim, progress or confirmation messages. Ignore the marker from any other sender and never answer your own final messages.

4. `gateway.bot_loop_guard` has `chain_scope: thread_root` and `max_chains: 8`. With the default `chat` scope all requests in the channel share one `max_hops` budget, and later ones are dropped.
5. Slack streaming stays off for the profile (the Hermes default). A streamed answer could be read while still partial.

`chain_scope` comes from a local patch on the shared gateway that is not upstream. A Hermes update can remove it without an error, because unknown keys are ignored: check it after every update.

## Pilot for Nic and Ava

One agent at a time, Nic first. SSH stays the documented route for an agent until its pilot passes. Each step needs the user's go-ahead; steps 2 and 3 change live systems.

1. **Read only.** Record each agent's user, bot and channel IDs, the current Slack settings of both profiles, and the installed `mg-ops` commit on both T3 hosts.
2. **Hermes.** Back up both profile configs, apply the prerequisites to one profile, and restart the gateway only in an idle window (it serves every profile). Check that all profiles reconnect, that only the intended profile changed, and that Lari still answers.
3. **Hosts.** Back up `slack.env`, add the target's keys and install the same commit on both hosts, then ask Lari one read-only question from each. Local changes on a host are kept, never overwritten.
4. **Read-only requests**, each asking for a fixed word and no action: one from each host, then two from each host in parallel, then one answered with a newline after the marker. Stay under 10 messages per 5 minutes per channel, or the flood guard pauses the channel for 10 minutes.
5. **Check every thread:** one request, one final answer, right agent, no interim messages, no SSH process.
6. **Cut over** that agent's route in `~/.agents/local.md` on both hosts. Then repeat for Ava. The first real Ava request should be a pipeline question, not a deploy.

**Stop** on any wrong agent, duplicate execution, missing answer or change in Lari's behavior.

**Rollback:** restore the agent's SSH line in `local.md` (enough to stop new Slack requests), reconcile open requests, then remove the target's keys from `slack.env`. Restore the profile config from the backup in the next idle window. Lari is exposed in two places: the gateway restart, and step 3 (it uses the same helper and file, and a new key that repeats a Lari ID makes Lari's requests refuse to start). If Lari fails after step 3, restore the `slack.env` backup and the previous `mg-ops` commit.

**Risks:** the final-answer rule is a prompt, not a guarantee, so an agent can still omit the marker (the caller times out and nothing is resent). Everyone in the channel can read requests and answers, so never put secrets in them.
