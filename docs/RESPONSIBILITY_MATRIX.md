# Responsibility matrix — who owns each MCP control

The audit's central governance finding: for each control, who owns it today
(Context7 / platform / tool vendor / shared / user / nobody), and whether a
non-technical user could realistically do their part. 18 controls. Status as of
1 Dec 2026; platform docs change — re-check before submission. "Not documented"
means not found in the pages reviewed, not proof the control is absent.

| ID | Control | Path | Owner | User can? | Status | Gap |
| --- | --- | --- | --- | --- | --- | --- |
| C-01 | Registry admission (who can publish a library) | Doc | Context7 | n/a | Open by design | Anyone with a GitHub account can register; open registry that feeds agent context is a structural risk Context7 accepts |
| C-02 | Publisher reputation signal (trust score, stars) | Doc | Shared | No | Weak | Reputation can be bought/hijacked; a non-tech user can't judge it |
| C-03 | Custom Rules screening at save time | Doc | Context7 | n/a | In place | Save-time only; sole public check is Noma's pre-disclosure test |
| C-04 | Title/description screening | Doc | Context7 | n/a | In place | Same save-time limits as C-03 |
| C-05 | Documentation body screening | Doc | Context7 | n/a | Partial | **Main residual gap after ContextCrush** — no separate step stated for doc snippets. This is R1. |
| C-06 | Library allow/block lists | Doc | Shared | No | Admin-only | Teamspace admins only; no help for a solo builder |
| C-07 | Vetting third-party MCP servers | All | User | No | Partial | Vetting sits with the party least able to do it |
| C-08 | Scanning tool definitions (schemas) | Schema | Platform | n/a | Partial | Replit scanner exists; effectiveness/re-check timing undocumented; Lovable no documented equivalent |
| C-09 | Schema pinning / change detection (rug pull) | Schema | Nobody | No | Missing | **No party owns this** — your proposed mitigation |
| C-10 | Filtering content returned by tools | Doc | User | No | Partial | User can't sanitize mid-session what a server returns, yet is told to. This is the R1 mitigation. |
| C-11 | Human approval of sensitive actions | All | User | Partly | In place | Only helps if the approver spots the bad step |
| C-12 | MCP server allowlisting | Shadow | Platform | No | Admin-only | Default is open; allowlist is admin-level |
| C-13 | Block agent-writable config that launches servers | Shadow | Tool vendor | n/a | Not documented | Path 3 may not apply to web platforms; Anthropic calls TrustFall out of threat model |
| C-14 | Consent prompt on connect/open | Shadow | Shared | Partly | In place | Whether it is informed consent is disputed |
| C-15 | Keep secrets out of agent-readable files | All (impact) | User | Partly | Partial | ContextCrush PoC targeted `.env`; where secrets live sets the impact score |
| C-16 | Agent memory integrity across sessions | Doc (R2) | Platform | n/a | Not documented | No documented control stops a poisoned instruction persisting |
| C-17 | Logging of MCP traffic | All | Platform | Partly | Partial | Metadata-only logs can't show which injected text caused an action |
| C-18 | Incident response & disclosure | All | Shared | Partly | In place | Unclear who owns harm from a poisoned upstream library hitting a user's project |

## Three key findings

1. **8 of 18 controls fall on the user (alone or shared) and a non-technical
   user can't fully do them.** Clearest in Replit's model: it adds guardrails but
   makes the user responsible for not feeding the agent unsanitized untrusted
   content — which a user cannot do mid-session.
2. **Nobody owns schema pinning (C-09)** — the control that would catch a server
   silently changing tool definitions after approval. Neither platform documents
   re-checking approved tools.
3. **Context7's fix leaves the documentation body as the open gap (C-05).**
   Save-time screening covers Custom Rules, titles and descriptions; no separate
   step is stated for doc snippets. That gap is exactly what R1 tests.
