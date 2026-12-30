# LocalAI Lean preset（opt-in）

Cloned from the installed `@deepseek-ai/dsh-web-app` `standard.patch.yml` (DSH 0.3.0-rc.5). The **only** removal is optional tool contributions:

- `tool-schedule` (schedule_create/edit/list/view)
- `workflow-ptc` + `tool-workflow` (workflow)
- `tool-plugin-manager`
- `tool-cordis` (cordis_inspect)

Everything else — persona, agent instructions, time context, bash/fs/search/jobs, skills/tool-skill, goal/planning, compaction, subagents, ask-user, todo, web, present, document — is copied verbatim from standard. System instructions and their behavioural constraints are untouched. The preset is a separate id `lean`; `standard` remains the default. Install the bundle directory through plugin_manager `install_bundle`, then choose **🧪 Lean** in a new session. Roll back by disabling/removing the `@local/dsh-local-lean-preset` bundle.
