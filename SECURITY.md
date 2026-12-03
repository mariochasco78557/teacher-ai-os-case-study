# Security

## Reporting a problem

If you find a vulnerability in this repo, or something that looks like a secret or real personal data, please use **Report a vulnerability** in the Security tab of this repository, so the report stays private. If that option is not available, open an issue that only asks for a private contact, without details.

This repo holds documentation and a small demo on fictional content. It has no credentials and no personal data, and nothing in it is deployed.

## Threat model

The system reads school email and Classroom data, and it can write to Google services after my approval. What matters most is the data about minors. After that come the OAuth tokens that reach the school's Google Workspace and the API keys of the model provider.

The vectors below come from incidents confirmed between September and November 2026. In most of them the attacker did not break into the provider. They stole or abused something on the customer's side, such as a credential or a session, and that is the side I can control.

| Vector | Recent confirmed example | In place | Rolling out (from December 2026) |
|---|---|---|---|
| Stolen credentials and sessions (infostealer malware, session cookies) | Session cookies for Claude accounts stolen and reused to get past two-step verification ([source](https://venturebeat.com/security/stolen-claude-session-cookies-can-reach-corporate-gmail-through-grants-no-it-admin-can-revoke)) | Tokens in `0600` files outside Drive and repos. Mac with FileVault, which protects a machine that is switched off but not a live session | Tokens encrypted at rest with `systemd-creds` and data with gocryptfs on the server. One token per module, so one stolen token reaches less |
| MFA fatigue and passkeys added by attackers | Attackers in a Google Workspace tenant approved by repeated MFA prompts, then kept their own passkey after the password reset ([source](https://thehackernews.com/2026/11/russian-cold-relic-hackers-use-stolen.html)) | Nothing specific beyond the default protection of each account | Passkeys or phishing-resistant MFA on Google, GitHub and Anthropic. On any cleanup, revoke registered passkeys and devices, not only the password |
| Malicious extensions on the user's machine | A fake "Google Sheets" extension installed by malware kept reading Gmail after a password change ([source](https://www.malwarebytes.com/blog/news/2026/11/malware-steals-gmail-messages-using-a-fake-google-sheets-extension)) | Credentials are kept in `0600` files outside Drive and repos, not in the profile of any application | Credentials only in encrypted files or the OS keychain. Passkeys on Google and GitHub sessions. A periodic review of installed extensions and registered devices |
| Poisoned PyPI and npm packages | A PyPI package with a credential stealer that ran on every Python start, without being imported ([source](https://bleepingcomputer.com/news/security/microsofts-agent-framework-pypi-package-compromised-to-steal-credentials)) | The Node services on the server use only the standard library, so there is no npm package to compromise there. In this repo: pinned versions, Dependabot with a waiting period, actions pinned by commit | Lockfiles with hashes in the new repos. A waiting period before any new version |
| Stolen cloud and API keys | Keys taken from customer applications or from a third party that stored them, then used against the customer ([source](https://www.esecurityplanet.com/news/news-antifox-aws-credential-theft-cloudtrail/), [source](https://bleepingcomputer.com/news/security/opencode-hack-exposes-api-keys-amid-ai-distillation-attacks)) | Keys only on my machines, in `0600` files outside Drive and repos. gitleaks in CI | Encrypted tokens on the server, encrypted backups with `rclone crypt`, one token per module |
| Prompt injection from email or documents | No confirmed attack at scale yet. Public demonstrations against agents that read email exist, and it is the first risk in the [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/) | Closed tool profile with no Bash, Edit or Write, and a check in code that stops the call if it widens. The action server has no credentials. After reading outside content no action is direct. No send route for email. My approval for any write | The pseudonymization layer, so injected text cannot get a name the model never saw. Restore limited to the codes of the same request |

## Controls in this repo

1. CI runs the demo tests and gitleaks with a read-only token. Actions are pinned by full commit SHA, and the checkout does not keep credentials.
2. gitleaks runs on every push and pull request, and on the full history once a week. `.gitleaks.toml` adds rules for Telegram bot tokens, Google refresh tokens and OAuth client secrets.
3. Dependabot checks the demo dependencies and the GitHub Actions every week, with a waiting period before a new version is proposed.
4. `.gitignore` excludes environment files, tokens and local output folders.

## If something is compromised

The order matters, because a token rotated on an infected machine is stolen again.

1. Clean the machine first. Reinstall if in doubt.
2. Revoke the Google OAuth grants and tokens, then issue new ones with the minimal scopes per module.
3. Rotate every other key the system uses.
4. Review the passkeys, devices and app grants registered on each account, and remove what I do not recognise.
5. Check the logs for writes I did not approve, using the approval records.

## Sources

The examples above come from reports that the vendors or several serious outlets confirmed. For the mitigations I follow [CISA on phishing-resistant MFA](https://www.cisa.gov/sites/default/files/publications/fact-sheet-implementing-phishing-resistant-mfa-508c.pdf), [Google's OAuth 2.0 best practices](https://developers.google.com/identity/protocols/oauth2/resources/best-practices), [GitHub push protection](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection) and the [OWASP Top 10 for Agentic Applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/).
