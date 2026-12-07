# Sources

Checked 1 Dec 2026. Platform and framework pages change — re-check before
submission. "Not documented" in the matrix means not found in these pages, not
proof a control is absent.

## Case and platforms

| Code | Source | Used for | Link |
| --- | --- | --- | --- |
| S1 | Noma Security — ContextCrush write-up | Attack chain, PoC (.env exfil, deletion), root cause, weak trust signals | https://noma.security/blog/contextcrush-context7-the-mcp-server-vulnerability/ |
| S2 | Context7 — ContextCrush: what changed | Fixes + dates, what is still served to agents, who can register, admin controls, residual risk | https://context7.com/guides/contextcrush |
| S3 | NVD — CVE-2026-75130 | Official vulnerability record | https://nvd.nist.gov/vuln/detail/CVE-2026-75130 |
| S4 | Replit — shared responsibility model | Who owns MCP vetting, prompt-injection hygiene, approvals, secrets, agent memory, incidents | https://docs.replit.com/references/security/shared-responsibility-model |
| S5 | Replit — MCP directory | MCP security scanner (tool definitions and planned executions) | https://docs.replit.com/replitai/mcp/directory |
| S6 | Replit — connecting MCP servers | Servers added through the Integrations pane | https://docs.replit.com/replitai/mcp |
| S7 | Lovable — integration security | Connector gateway, custom MCP outside it, metadata-only logging, user duties | https://docs.lovable.dev/integrations/security |
| S8 | Lovable — admin controls | Custom MCP on by default; admin switches; registries; local desktop servers | https://docs.lovable.dev/integrations/admin-controls |
| S9 | Adversa AI — TrustFall disclosure | Project-scoped MCP config auto-start; per-CLI trust dialogs | https://adversa.ai/blog/trustfall-coding-agent-security-flaw-rce-claude-cursor-gemini-cli-copilot/ |
| S10 | Developer Tech — TrustFall coverage | Adversa's recommendations (block project-dir MCP settings, deny-by-default) | https://www.developer-tech.com/news/ai-coding-clis-trustfall-mcp-server-execution-risk/ |
| S11 | Dark Reading — TrustFall coverage | Anthropic's position that the issue is outside its threat model | https://www.darkreading.com/application-security/trustfall-exposes-claude-code-execution-risk |

## Scoring method

| Source | Used for | Link |
| --- | --- | --- |
| OWASP AIVSS v0.8 | Severity formula, agentic factors, threat multiplier, mitigation factor, bands (pre-1.0) | https://aivss.owasp.org/ |
| FIRST CVSS v3.1 specification | Base score equations and metric constants | https://www.first.org/cvss/v3.1/specification-document |
| FAIR Institute — What is vulnerability? | Vulnerability = probability a threat event becomes a loss event | https://www.fairinstitute.org/blog/what-is-vulnerability |
| NIST SP 800-30 Rev. 1 | Four-step process; G-4 probability bands for the likelihood level | https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-30r1.pdf |
| Promptfoo — red-team risk scoring | Industry tool combining severity with measured ASR | https://www.promptfoo.dev/docs/red-team/risk-scoring/ |
| MCPTox (arXiv 2508.14925) | ASR prior: 36.5% average across 20 agents | https://arxiv.org/abs/2508.14925 |
| MCP Pitfall Lab (arXiv 2604.21477) | ASR prior for multi-step attacks: 27.3% | https://arxiv.org/pdf/2604.21477 |
| Beyond Attack-Success Rate (arXiv 2607.07474) | Grade impact by reversibility/scope/privilege; binary ASR hides harm | https://arxiv.org/abs/2607.07474 |
| Bahar & Wazan (arXiv 2412.20087) | CVSS barely varies across LLM attacks — cross-check only | https://arxiv.org/abs/2412.20087 |
| The Framing Gap (arXiv 2608.27092) | Agent red-team practice: matched trials, ASR with 95% Wilson CI | https://arxiv.org/pdf/2608.27092 |
| Microsoft MSRC AI bug bar | Cross-check: zero-click exfil via prompt injection is Critical | https://www.microsoft.com/en-us/msrc/aibugbar |
