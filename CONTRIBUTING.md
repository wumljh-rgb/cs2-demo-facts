# Contributing

A test that reproduces an ambiguous observation is helpful even without a fix.

1. Create a small synthetic table map. Do not commit game recordings, player identities, exported reports, tokens, private paths, chat or proprietary assets.
2. Document the event name, its source columns and the intended interpretation. Keep reported values separate from inferences. Include absent, duplicate and zero-valued inputs.
3. For a new table, adjust the allowlist, account for participant roles, document the projection, update the viewer and add a test.
4. Run the offline commands in the README. State exactly which optional integrations you ran, including the Python and parser versions.

Please keep the JSON path free of runtime dependencies. Changes to the meaning of an existing field require a versioned migration. Do not treat a sample's row count as a universal property of the game.

For a potential disclosure of private information, use the repository's private security reporting option if enabled. Otherwise request a private contact channel without disclosing sensitive details.
