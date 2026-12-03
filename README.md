<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img alt="Teacher AI OS: agents, Google APIs and human approval for a teacher's work outside the classroom" src="docs/assets/banner-light.svg" width="100%">
</picture>

**An AI system I built around my own teaching job and use every day. This repo is the case study and the index of the code I publish from it.**

[![CI][ci-badge]][ci-url]
[![License: MIT][license-badge]](LICENSE)
[![Python][py-badge]](demo/)
[![Data: fictional only][data-badge]](DATA_PROTECTION.md)
[![Changelog][changelog-badge]](CHANGELOG.md)

[Versión en español](README.es.md) · [Repositories](#repositories-in-this-series) · [Architecture](#architecture) · [Data protection](DATA_PROTECTION.md) · [Security](SECURITY.md) · [Demo](demo/)

</div>

## TL;DR

1. I teach Technology at a public secondary school in Navarra, Spain. Since September 2026 I have been running an AI system for the work around my classes: email, deadlines, grading data and teaching materials.
2. The rule behind every part is that the model proposes, while code and I decide. Every external write passes checks in code, and the ones that matter wait for my approval on Telegram.
3. Grades are arithmetic, so there is no model in that path. Where a model does read text, my goal is that it never sees who anyone is, and that is the layer I am rolling out now.
4. The real code touches school data, so it stays private. What I publish are clean rewrites of each pattern with fictional data, listed below.

## Repositories in this series

| Repository | What it shows | Key point |
|---|---|---|
| [`llm-pii-pseudonymizer`](https://github.com/mariochasco78557/llm-pii-pseudonymizer) | A local layer that swaps names and other personal data for stable codes before any model call and puts them back only on my machine | Pseudonymization before any model call, with stable codes and local restore |
| [`telegram-agent-human-approval`](https://github.com/mariochasco78557/telegram-agent-human-approval) | A Telegram agent for one owner where the model can read, but every change becomes a card I approve, and it runs once | A model that reads, while every change waits for one human approval and runs once |
| [`classroom-grading-pipeline`](https://github.com/mariochasco78557/classroom-grading-pipeline) | Google Classroom read through a transport that only allows GET, grading rules in a config file and spreadsheets, with no model in the path | Read-only Classroom access, grading rules in config, and no model in the path |
| [`demo/`](demo/) | Teaching materials as code: Markdown with a YAML header becomes PDF and DOCX, with its own tests | In this repo |

Related public repos I have already published:

| Repository | What it is |
|---|---|
| [`claude-code-toolkit`](https://github.com/mariochasco78557/claude-code-toolkit) | Claude Code hooks, subagents in model tiers, skills that save a session checkpoint and a knowledge router that runs on each prompt |
| [`agent-observability-posthog-template`](https://github.com/mariochasco78557/agent-observability-posthog-template) | Traces headless `claude -p` pipelines into PostHog analytics and error tracking, so the agents can query their own runs |
| [`ai-tutor-secretary-template`](https://github.com/mariochasco78557/ai-tutor-secretary-template) | A secretary app template for teachers (Next.js, Prisma, Zod) with validated imports and draft reports behind a privacy check that fails closed, on synthetic data |
| [`transcription-stack-template`](https://github.com/mariochasco78557/transcription-stack-template) | Meeting transcription on your own server with faster-whisper and speaker diarization, summaries by a model, and a SQLite queue that delivers to Drive or Telegram |

## The problem

Around the teaching there is email from families and colleagues, deadlines from the school administration, class diaries, grading in Google Classroom and materials for each session. Three things made this harder than a normal automation project:

1. The data is about minors. Names and grades must not end up in a prompt or in a shared folder by accident.
2. Colleagues depend on the result. A cover teacher needs the material on the right morning, and a wrong grade reaches a family.
3. I am the only user and the only operator, so the system has to tell me when something breaks.

## Architecture

```mermaid
flowchart LR
  me(["Me: Telegram and laptop"])
  cc["Mac with FileVault: Claude Code, orchestrator and subagents"]
  subgraph srv["Linux server, systemd user units"]
    bot["Telegram bot (Node)"]
    asr["Local Whisper for voice notes"]
    timers["Timers: email to tasks, deadlines, morning brief"]
    pii["Pseudonymization before each model call (rolling out)"]
    agent["claude -p with a closed tool profile"]
    mcpr["Own MCP server: read only"]
    mcpa["Own MCP server: actions, no credentials"]
  end
  llm[("Anthropic models")]
  google["Google APIs: Classroom, Drive, Docs, Sheets, Gmail, Calendar"]
  clickup["ClickUp API"]
  cc -- "code, tests and deploys" --> srv
  me <--> bot
  bot --> asr
  bot --> pii
  timers --> pii
  pii -- "codes instead of names" --> agent
  agent --> llm
  agent --> mcpr
  agent --> mcpa
  mcpa -- "Unix socket, token valid for one turn" --> bot
  bot -- "approval card" --> me
  bot -- "allowlisted writes after approval" --> google
  mcpr -- "GET only" --> google
  timers --> google
  timers --> clickup
```

I build on the Mac with Claude Code. The services run on a Linux server as systemd user units with CPU and memory caps, and every unit has an `OnFailure` alert that sends me "X failed" on Telegram. Tokens live in files only my user can read, outside Drive. Data with student names lives in a private directory outside Drive, and code checks the destination before any write that carries a name.

## What I built

**1. Telegram assistant.** In daily use since late September 2026.
I write or send a voice note, which faster-whisper transcribes on the server. The bot calls `claude -p` with a closed profile: read tools and my two MCP servers, with no Bash, Edit or Write. If someone widens that tool list, a check in code stops the call. The read server only makes GET requests. The action server has no credentials at all. It forwards each request over a Unix socket to the bot, with a token valid for that turn only, and the bot turns it into a card:

```
Proposal: Group B, design report due 12 Dec.
Create the task and the calendar entry?
[Approve] [Edit] [Discard]   expires in 24 h
(fictional example)
```

If the message is a forwarded email or the agent has read outside content, no action can be direct, which is my defence against prompt injection. Two actions skip the card on purpose: a diary note, which has an undo button, and a Gmail draft, which only I can send. At weekends and outside school hours the bot stays quiet and queues what it has.

**2. Email to tasks.** In production since mid September 2026, second version after an audit.
A timer reads new mail with `gmail.readonly` during the day. Names are replaced with codes before any model call. Known formats are handled by rules with no model. The rest goes to Haiku through `claude -p` with no tools and a JSON Schema for the output, and Sonnet takes the senders that matter most. Code validates the JSON, creates the ClickUp task and checks a dedup marker first, so the same email never makes two tasks. The Gmail transport can create drafts, but it has no route to send them.

**3. Grading from Classroom, read only.** Used for the grades of the first term, in November 2026.
A client that only allows GET on a short list of paths extracts the grades to a private file, and my calculation rules turn them into a Google Sheet. There is no model in this path, because grades are arithmetic. The system flags the cases I need to confirm, and I decide the final marks. A separate verifier and a count done by hand checked the result.

**4. Materials as docs-as-code.** A complete teaching unit delivered this term.
A master design file is the contract, and agents cannot edit it. Subagents write Markdown with a YAML header, and build scripts produce PDF and DOCX on the official template. Delivery uses the Drive and Docs APIs. Nothing happens without `--real`, and a backup copy comes first. Existing Google Docs are updated in place, so their links keep working, and every file is checked by MD5 against the local copy. Legal citations do not come from the model's memory. I downloaded the official regulations and curricula and checked the citations in the unit design against them, which found several wrong ones that I corrected.

**5. Classroom material scheduled by API.** Used twice to cover my classes during an absence.
Materials are created as drafts with a scheduled publish time and then checked by listing them through the API. I have not checked on its own that Classroom publishes a scheduled draft exactly on time.

## How I work with agents

The main Claude Code session only orchestrates. It hands out the work and checks the result. Haiku does discovery, Sonnet does routine implementation and Opus reviews architecture and security. Each subagent owns its own files. After each relevant change an independent verifier returns PASS, PASS WITH WARNINGS or FAIL. One adversarial review with a larger model found that data with names was stored in the wrong place, so I moved it out of Drive. Codex audits architecture questions, and Claude Code only builds what I approve.

Continuity lives in files. Every session ends with a handoff file that records the open risks and the prompt for the next session. Decisions are logged with the alternatives I rejected.

## Guardrails

| Risk | Control |
|---|---|
| The model writes something wrong | The action server has no credentials. The bot writes after code checks and my approval |
| An email goes out by mistake | No send route in the transport, plus a test that searches the whole codebase for one |
| A Classroom post reaches students | The class preparer can only create drafts, and this is fixed in the code. Scheduled materials are drafts with a publish time, and I check by API that they went out |
| Prompt injection from a forwarded email | After reading outside content, no action is direct |
| Student names reach the model | Codes instead of names before each call in email and meetings, a personal data scan in the test suite, and one shared layer for every call on the way |
| An action runs twice | Dedup markers and an approval that only counts once |
| A bulk write goes wrong | Dry run by default. Real mode needs a flag and the hash of the plan I previewed |
| A job fails and nobody notices | An `OnFailure` alert per unit, with metadata only |

## Data protection

I do not trust encryption for what the model sees. I trust the model not seeing the data. Encryption protects data on a disk or in a backup, but it cannot help once the text is inside a prompt, so the main control is that names never get there.

Two columns, as they are today:

| In place | Rolling out (from December 2026) |
|---|---|
| Mac with FileVault | Pseudonymization layer before any model call ([`llm-pii-pseudonymizer`](https://github.com/mariochasco78557/llm-pii-pseudonymizer)) |
| Credentials in files with `0600` permissions | Encryption at rest on the Linux server: gocryptfs for data, `systemd-creds` for tokens |
| TLS on every connection | Encrypted backups with `rclone crypt` |
| School data stays in the school's Google Workspace | One token per module with minimal scopes |
| Minimal scopes on the read modules | Passkeys or phishing-resistant MFA on Google, GitHub and Anthropic |
| My approval for any write, drafts by default | AI provider privacy settings reviewed, logs without personal data, automatic deletion |

One honest gap: some flows send text to the model today, such as email classification and meeting summaries. They swap known names for codes first, but each flow does it in its own way, and that is why one shared layer is going in front of every call. Full detail in [`DATA_PROTECTION.md`](DATA_PROTECTION.md).

## Security

[`SECURITY.md`](SECURITY.md) has the threat model. It takes the attack patterns behind recent confirmed incidents (stolen credentials and sessions, MFA fatigue and passkeys added by attackers, malicious extensions, poisoned PyPI and npm packages, stolen cloud keys, prompt injection) and shows which control covers each one, with the same split between what is in place and what is rolling out. This repo runs gitleaks and the demo tests in CI, with actions pinned by commit and a read-only token.

## Testing and evals

The private suite has about 3,400 automated test cases, and the last recorded full run passed 3,415 with 0 failures in September 2026. Most tests use fake versions of every outside service, the model included, so they never touch the network. The bot also has tests where it talks to its MCP server over the real socket with a fake model. If the agent gets a new tool, a test fails.

For the parts with a model I check with code first. The output must match a JSON Schema, and then Node checks what a schema cannot, such as dates in local time and the absence of full names. Then I compare against known truth. For example, I audited real decisions of the email classifier on my own inbox and turned every miss into a rule and a test.

## Failures that became rules

1. **A title is not a file.** The agent flagged two materials as out of date because their titles named last year, but the files were current. Now it checks Drive metadata before acting.
2. **A scope is not a barrier.** I assumed `gmail.modify` could not send mail. It can. The barrier is now the missing send route, confirmed by a test and by a check on real Google.
3. **Copying a file breaks links.** Republishing with `cp` created new Drive files with new ids. Now I write in place, and a check fails if an id changes.
4. **Exit code 0 is not a deploy.** `clasp push` returned 0 and uploaded nothing. My deploy script now simulates first, compares local and remote fingerprints and can roll back.
5. **Tests that never ran the real code.** Several defects passed the suite because the Node tests did not run the Apps Script files. I built a fake Apps Script runtime that runs the real code with no network.
6. **The classifier missed dated notices.** Haiku marked notices with a future date as information only. Now a future date makes a task by rule.

## What I would do next

1. Finish the pseudonymization layer and put it in front of every model call, including the bot.
2. Measure the time saved with a before and after log per task type, because today it is my estimate.
3. Build a golden set for the email classifier: real emails I label by hand, to measure precision and recall per class and compare Haiku with Sonnet.
4. Run the full private suite in CI and publish the result, because the last recorded run is from September.
5. Keep latency and cost per question for the bot. It already calculates latency but does not store it.
6. Activate the lesson preparer, which is tested but has never run in write mode, with a limit of one item first.

## Runnable demo

The real code is not public because it touches school data. [`demo/`](demo/) is a small runnable version of the docs-as-code generator on fictional content. It turns Markdown with a YAML header into PDF and DOCX files, and its 8 tests run in CI. The steps to run it are in [`demo/README.md`](demo/README.md).

## Privacy

No student, staff or school data is included. All examples are fictional.

Written by Mario Chasco, December 2026. License: MIT for the code. Text and diagrams © 2026 Mario Chasco.

[ci-badge]: https://img.shields.io/github/actions/workflow/status/mariochasco78557/teacher-ai-os-case-study/ci.yml?branch=main&style=flat-square&label=CI
[ci-url]: https://github.com/mariochasco78557/teacher-ai-os-case-study/actions/workflows/ci.yml
[license-badge]: https://img.shields.io/badge/license-MIT-blue?style=flat-square
[py-badge]: https://img.shields.io/badge/demo-Python%203.12-3776AB?style=flat-square&logo=python&logoColor=white
[data-badge]: https://img.shields.io/badge/data-fictional%20only-0B5563?style=flat-square
[changelog-badge]: https://img.shields.io/badge/version-0.2.0-555?style=flat-square
