# Working on Frigate Media Backup

Start with the [development checks](README.md#development) and [example configuration](examples/config.yaml). Trace each artifact through [the worker](src/frigate_media_backup/service.py) and [SQLite state](src/frigate_media_backup/state.py). Keep real recordings, credentials and state databases out of fixtures. Check the [publication triggers](README.md#release) before any requested push.

<!-- agent-handbook:begin -->
## Shared engineering handbook

Read the relevant checked-in guide for your task. Local project rules take precedence.
- **Common** · [architecture review](docs/shared/common/architecture-review.md) · [commits](docs/shared/common/commits.md) · [data integrity](docs/shared/common/data-integrity.md) · [development](docs/shared/common/development.md) · [independent review](docs/shared/common/independent-review.md) · [testing](docs/shared/common/testing.md)
- **Python** · [development](docs/shared/python/development.md)

Keep [implementation and release plans](docs/shared/common/development.md#implementation-and-release-plans) in `docs/plans/` by default.

Seek [architecture review](docs/shared/common/independent-review.md#before-implementation) before implementing substantial design decisions.
By default, ask a subagent for an [independent review](docs/shared/common/independent-review.md#before-committing) before committing non-trivial code changes.

Read the commit guide and commit verified changes locally by default. Use Conventional Commits with a `Testing:` paragraph.
Keep history linear. Never create merge commits. Rebase branches onto the latest `main`. On GitHub, use **Rebase and merge** for pull requests.
Amend the original unpushed commit for rework where permitted. If a required check is blocked, ask and wait for approval.

Use subagents when useful and available. Prefer lower-cost models for well-defined tasks.
You may improve shared files here. Keep project details local. If you edit a listed file or this section, tell the user in your final response
that a handbook sync is needed. List each changed path and why it changed. Leave distribution to the maintainer.
<!-- agent-handbook:end -->
