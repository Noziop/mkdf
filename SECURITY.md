# Security policy

## Supported versions
Only the latest release on [PyPI](https://pypi.org/project/mkdf/) receives fixes.

## Reporting a vulnerability
Please **do not open a public issue**. Use GitHub's private
[security advisory form](https://github.com/Noziop/mkdf/security/advisories/new).
You will get an answer within a few days.

## Scope notes
- Generated stacks are development setups: random secrets in `.env`, data services bound to `127.0.0.1`, `DEBUG=true`. Do not deploy them as is.
- The web interface (`mkdf web`) listens on `127.0.0.1` only and has no authentication: do not expose it.
