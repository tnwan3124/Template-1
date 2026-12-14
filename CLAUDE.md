# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this workspace is

Not a software product — it is a penetration-testing workspace. Each subdirectory is one authorized engagement with its own target, accounts, tooling, evidence and report. There is no build, lint, or test suite. "Running" something here means sending traffic to a live target, so the engagement's Rules of Engagement (RoE) govern every command.

| Path | Contents |
|---|---|
| `.claude/agents/`, `.claude/commands/` | pentest-ai subagents. `_scope-guard.md` is a shared scope-enforcement block, not an agent |
| `.claude/commands/pentest.md` | `/pentest <project>`: start (bootstrap + coordinator) or resume an engagement |
| `QUY_TRINH_PENTEST.md` | Quy trình pentest Blackbox / Greybox / Whitebox (Functrack, Bugtrack, retest) |
| `_template/` | Engagement template: `bootstrap.py`, generic `tools/` (board, project, set_status, mask_secrets, crawl, analyze_crawl), `docs/` (STATUS, test-plan, BRIEF-common, COORDINATOR), `sample/` input files |

## Starting a new engagement

The user drops a folder `<project>/` containing only `CLAUDE.md` (scope with a `- Target:` line, an accounts table with username + password columns, tokens) and `func_tracking.xlsx` (functions/endpoints, optional role columns). When the user says "bắt đầu" / "start" / `/pentest <project>` and that folder has no `STATUS.md`, follow `.claude/commands/pentest.md`: run `python _template/bootstrap.py <project>`, this session becomes the coordinator ("server") on the board, writes the test plan and asks for approval of Phase 0. No traffic is sent to the target before that approval. If the user gives no name, pick the single folder with `CLAUDE.md` but no `STATUS.md`; if there are several (or none), ask.

## Resuming an engagement (state lives on disk, not in the conversation)

Each engagement folder keeps `STATUS.md` (current phase, what is running, what is approved / forbidden, next step) and `coordination/` (written by `tools/board.py`: which agent holds which workstream, plus an append-only log). Before doing anything for an engagement (even when the user only says "start"), read its `CLAUDE.md` and `STATUS.md`, then from that folder run `python tools/board.py join` (unique session name) and `python tools/board.py next <name>` (atomically hands out one approved, unclaimed task). If `next` gives no task, send no traffic: tell the user what is pending and stop. Only the coordinator recorded on the board may queue/approve work and edit `STATUS.md`; workers update only the board, Functrack and their own findings. Approvals recorded in `STATUS.md` are the only approvals that carry over between sessions. Engagement folders hold client data and are never committed: `.gitignore` tracks only the shared brain (`CLAUDE.md`, `.claude/`, `_template/`, docs). Never `git add -f` anything inside an engagement folder.

## Rules of Engagement that recur across engagements

Re-read the RoE the user gives for each engagement. They have consistently included:
- Only the in-scope host(s) and the subdomains that have interaction with (sending request to) during runtime.
- For third-party hosts referenced by the app (analytics, OAuth providers, ...), always consider their role in the application architecture and propose only relevant testcases that could impact the targeted hosts.
- Always propose your detail test plans and ask for my approval before proceed.
- Always use the latest version of OWASP Testing Guide for Web / Mobile / API / Desktop / LLM ...
- Follow cross-FQDN redirects to analyse outbound data only, never run any tests on those.
- `User-Agent: HPTTest` on every request, and every free-text input must contain `HPTTest`. Any deviation is listed in the report's RoE section.
- Only test for account lockout at the end of the engagement.
- Destructive or sensitive actions only with explicit user approval; cancel what you create where possible.
- For injection testing, only use safe payload to demonstrate the vulnerability and its impact.
- Ensure the payload mutation to cover all testcase possibilities.
- Prioritize test on interaction flow from UI with playwright (browser) for web app and mobilewright (Android/iOS device) for mobile app over raw API.
- Alwasy use `https://mgrhersm39.rbmock.dev/` to test out-of-band testcases.
- Never copy passwords into findings, reports or evidence.
- Always create a role/privilege matrix and ensure IDOR/BOLA/BFLA testcases cover the matrix.
- Ensure coverage of all testcases on all entry points
- Use CVSS 4.0 for finding severity calculation
- Every finding must be backed up with strong evidence including request/response or screenshot. Truncate irrelevant content and mask any sensitive data in response body.
- Every engagement must log all found entry point in format: Function | URL | HTTP method | parameters.
- Every traffic you send in engagement must be logged, prioritize Burpsuite project if possible or text file.

## Findings format

Every findings of an engagement must be noted following the below structure:
| Field | Contents |
|---|---|
| Finding name | Naming following recipe :[Impact] resulting from [cause] in function [func] ([term]) (CVE-ID) |
| Description | Describe what is the vulnerability, what is the root cause, what are the potential risks and impact, what can an attacker perform by exploiting it |
| Remediation | Provide clear recommendations that are closely aligned with the current state of the vulnerability. If multiple remediation options exist, list at least two, prioritizing comprehensive fixes followed by temporary workarounds. For issues requiring an update to a framework, technology, or similar component, clearly specify the minimum **Major** and **Minor versions** required to resolve the vulnerability, as well as the **latest available version**. |
| Reference | Include reference links based on OWASP testcases, Portswigger, or public Proofs of Concept (PoCs). For vulnerabilities requiring a version update, provide a link to the patch or fix issued by the manufacturer/vendor of the affected technology. |
| CVSS | The score must accurately reflect the current state of the vulnerability. In cases where the vulnerability is a CVE associated with a library or framework, use the CVSS score assigned to that CVE. If multiple CVEs are involved, use the score of the CVE with the highest rating. |
| Affected location | Clearly specify the affected URL/Endpoint, parameter, and function (provide the full path to the affected function) |
| Steps to Reproduce | Demonstrate the steps taken to exploit the vulnerability so that the client can reproduce it. Provide specific details regarding the account/access privileges used to demonstrate the vulnerability. |
| Evidence | Provide sufficient evidence to reproduce and verify the vulnerability. Include a separate piece of evidence for each instance, numbered sequentially to correspond with the affected locations (1, 2, 3, ...). |

## Burpsuite project rule

- Always use `Target scope` with identified targets after recon
- Always save project file after finish testing

## Report format

### Engagement information

| Mục tiêu |  |
| Phương pháp |  |
| Nền tảng công nghệ |  |
| Thời gian |  |

### 1. Tóm tắt điều hành (Executive Summary)

- Tóm lược kết quả đánh giá, các lỗ hổng đã tìm được và ảnh hưởng của chúng
- Các vấn đề đã được đánh giá và chưa được đánh giá
- Khuyến nghị
- Bảng các lỗ hổng đã tìm được: | ID | Tên lỗ hổng | CVSS | Mức độ |

### 2. Phạm vi (Scope)

- Các phạm vi đã đánh giá
- Các tài khoản đã sử dụng để đánh giá
- Ma trận vai trò / phân quyền (Role Matix): | Chức năng | Vai trò 1 | Vai trò 2 | ... |

### 3. Chi tiết lỗ hổng

- Thông tin chi tiết từng lỗ hổng theo format quy định

### 4. Các hạn chế trong quá trình đánh giá

- Các chức năng không hoạt động / lỗi (nếu có)
- Các vấn đề có thể là lỗ hổng nhưng chưa được kiểm chứng và điều kiện cần để kiểm chứng
- Khuyến nghị để khắc phục các hạn chế

### 5. Độ phủ đánh giá (Coverage Matrix)

- Bảng entry point theo format đã quy định
- Bảng độ phủ: | URL | Các testcase đã thực hiện
