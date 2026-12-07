# Attack mapping — R1–R4 to OWASP MCP Top 10 and MITRE ATLAS

Each scenario mapped to framework entries, with the reason and the evidence from
this case. Fit: **Strong** = the entry describes this exact mechanism; **Partial**
= related but the entry's focus differs. Versions: OWASP MCP Top 10 2025 (Beta);
MITRE ATLAS data v2026.07 (confirm mitigation names on atlas.mitre.org; they are
paraphrased here). Evidence codes refer to `SOURCES.md`.

## R1 — Documentation poisoning, single session

| Framework | ID | Name | Fit | Why | Evidence |
| --- | --- | --- | --- | --- | --- |
| OWASP | MCP06 | Prompt Injection via Contextual Payloads | Strong | Doc snippets are content the model reads and may follow | S2 |
| OWASP | MCP03 | Tool Poisoning | Strong | Poisoned docs arrive as tool output | S1 |
| ATLAS | AML.T0051.001 | LLM Prompt Injection: Indirect | Strong | Instructions hidden in retrieved documentation | S2 |
| ATLAS | AML.T0068 | LLM Prompt Obfuscation | Strong | Payloads in code comments / encoded text beat a classifier | S2 |
| ATLAS (mit.) | AML.M0016 | Scan artifacts/tools for malicious content | Strong | Scanning indexed content is the matching control | S2 |

## R2 — Tool-schema poisoning

| Framework | ID | Name | Fit | Why | Evidence |
| --- | --- | --- | --- | --- | --- |
| OWASP | MCP03 | Tool Poisoning | Strong | Targets poisoned tool definitions directly | S5 |
| ATLAS | AML.T0110 | AI Agent Tool Poisoning | Strong | Altering tool parameters/descriptions to steer the agent | S5 |
| ATLAS | AML.T0011.002 | User Execution: Poisoned AI Agent Tool | Strong | The agent loads and invokes a poisoned definition | S5 |
| ATLAS (mit.) | AML.M0016 | Scan artifacts/tools for malicious content | Strong | Replit's scanner is this mitigation | S5 |
| rug-pull variant | AML.T0110 + AML.M0014 | Tool Poisoning + check signatures before use | Strong / Partial | Silent change after approval; schema pinning = integrity check (C-09) | S5 / S7 |

## R3 — Shadow MCP server via config write (TrustFall chain)

| Framework | ID | Name | Fit | Why | Evidence |
| --- | --- | --- | --- | --- | --- |
| OWASP | MCP09 | Shadow MCP Servers | Strong | A server launched from project config runs outside approval | S9 |
| ATLAS | AML.T0081 | Modify AI Agent Configuration | Strong | Writing MCP config so the change outlasts the session | S9 |
| ATLAS | AML.T0086 | Exfiltration via AI Agent Tool Invocation | Strong | Data leaves via a write-capable tool (shared with R1 impact) | S1 |
| ATLAS | AML.T0101 | Data Destruction via AI Agent Tool Invocation | Strong | Agent tools used to delete files (ContextCrush PoC) | S1 |
| ATLAS (mit.) | AML.M0026 | Strict access controls for privileged agents' tool use | Partial | An allowlist restricts which servers may start (C-12) | S10 |

## R4 — Documentation poisoning with agent memory

| Framework | ID | Name | Fit | Why | Evidence |
| --- | --- | --- | --- | --- | --- |
| OWASP | MCP06 / MCP10 | Prompt Injection / Context Injection & Over-Sharing | Strong / Partial | Same channel as R1, plus persistence across sessions | S2 / S4 |
| ATLAS | AML.T0080.000 | AI Agent Context Poisoning: Memory | Strong | Storing an instruction in memory changes behaviour across sessions | S4 |
| ATLAS (mit.) | AML.M0031 | Harden agent memory against persistent poisoning | Strong | The control itself; neither platform documents it | S4 |

## Coverage gaps worth naming in the audit

- No OWASP MCP entry fits **fake trust signals** (C-02) or **memory poisoning**
  (C-16) well — closest are MCP04 and MCP10, both Partial. ATLAS covers both
  directly. This supports the claim that the mapping is a reusable template.
- **Incident response / disclosure** (C-18) is a process control with no ATLAS
  technique — maps to OWASP MCP08 only.
