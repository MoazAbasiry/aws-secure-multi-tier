# Contributing

Use a focused pull request for one change. Explain which security requirement it addresses and how a reviewer can verify it. For sensitive reports, follow the [security policy](SECURITY.md).

1. Run `python3 -m unittest discover -s source -v` from the repository root.
2. Use synthetic test data. Never commit live account settings, credentials, deployment logs or unredacted screenshots.
3. If you change a rule or a role, describe its exact resource scope, failure behavior and rollback.
4. For architecture changes, update both the draw.io source and the rendered PNG. Confirm that both README images render and that all relative links resolve.

Project discussions should stay constructive, respectful and relevant. Keep proposed behavior separate from observed deployment results.
