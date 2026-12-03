# Data protection

How the system handles personal data, what is in place today and what I am rolling out. I keep this file honest on purpose: a control that is still being set up goes in the second column.

## The principle

I do not trust encryption for what the model sees. I trust the model not seeing the data.

Encryption protects data at rest and in transit. It does nothing once the text is inside a prompt, because the model has to read it in clear. So the main control is upstream: names and other personal data are replaced with codes on my own machines before any model call, and the names come back only after the answer, also locally. Encryption is the second line, for the data that never goes near a model.

There is also a legal reason. The data is about minors, and the school authority is the data controller, not me. Encrypting my disk does not make it acceptable to send that data to a third party, so the design has to keep it away from the model in the first place.

## Where the data lives

| Data | Where it lives | Who reads it |
|---|---|---|
| School documents, Classroom, school email | The school's Google Workspace | Me, through my school account and the APIs |
| Grade extracts and anything with student names | A private directory outside Drive, on my machines | Only my user. Code checks the destination before any write that carries a name |
| OAuth tokens and API keys | Files with `0600` permissions outside Drive and outside any repo | Only my user |
| Text sent to the model | Prompts to Anthropic models | The provider, under its own terms. This is why names are replaced first |
| This repo | GitHub | Anyone. It contains no personal data, and every example is fictional |

## Controls

| Area | In place | Rolling out (from December 2026) |
|---|---|---|
| What the model sees | Email classification and meeting summaries swap known names for codes before the call | One pseudonymization layer before any model call, with an encrypted map that stays local ([`llm-pii-pseudonymizer`](https://github.com/mariochasco78557/llm-pii-pseudonymizer)) |
| Laptop | Mac with FileVault | |
| Linux server | Data with names in a private directory that only my user can read | Encryption at rest: gocryptfs for data, `systemd-creds` for tokens |
| Credentials | Files with `0600` permissions outside Drive and outside repos | One token per module with minimal scopes |
| Google access | Minimal scopes on the read modules. The Classroom grading client only allows GET | One token per module, so a stolen token reaches less |
| Network | TLS on every connection | |
| Writes | My approval for any write. Drafts by default in Gmail and Classroom | |
| Backups | | Encrypted copies with `rclone crypt` |
| Accounts | | Passkeys or phishing-resistant MFA on Google, GitHub and Anthropic |
| AI provider | | Privacy settings of the provider reviewed and written down |
| Logs | Failure alerts carry metadata only | Logs without personal data, and automatic deletion after a fixed period |

## What the model sees today

Some flows send text to the model today. The email classifier and the meeting summaries swap the names they know for codes before the call. The weak point is that each flow does this in its own way, and a name that the flow does not know can still get through. The bot is also allowed to read a meeting transcript when I ask it about that meeting, which is an exception I accepted and logged, not a side effect.

That is why I am putting one shared layer in front of every model call. It detects personal data with rules in code, with no model involved, replaces it with stable codes, keeps the map encrypted on my machine, and only restores the codes that belong to the same request. A prompt injection cannot make it reveal a name that was never in that request.

## Limits of encryption on the server

The Linux server is a rented machine with no hardware key store. `systemd-creds` there uses a key on the host, so it protects copies and backups of the tokens, but not an attacker who is already root on the machine or the hosting provider. gocryptfs protects the data while it is not mounted. While a service has it mounted, the data is readable on that machine. Both are useful, and neither replaces keeping names away from the model.

## Grades

There is no model in the grading path. The grades come from Classroom through a read-only client, my calculation rules turn them into a spreadsheet, and I decide the final marks. A wrong grade reaches a family, so this path is arithmetic in code, checked by a separate verifier and by hand.

## In this repo

1. No student, staff or school data. Every example is fictional.
2. gitleaks runs in CI on every push and pull request, and on the full history once a week.
3. Credentials and local output folders are excluded in `.gitignore`.

If you find something here that looks like real personal data, please report it as described in [`SECURITY.md`](SECURITY.md).
