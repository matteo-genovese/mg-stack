# Free OpenCode models ledger

Copy to `~/.agents/free-models.md` (the installer does it if missing). `mg-orchestration` reads it before delegating to free models and updates it after every trial. Never commit your copy.

Default: `<provider/model-id-free>`

One line per model: id | status (default / pool / trial / dropped) | date | verdict with evidence. Pool order is the fallback order on rate limits. Check the live list with `orchestrator_capabilities` (`search: "free"`).

- `<provider/model-id-free>` | default | YYYY-MM-DD | why it is the default
- `<provider/other-model-free>` | trial | YYYY-MM-DD | untested
