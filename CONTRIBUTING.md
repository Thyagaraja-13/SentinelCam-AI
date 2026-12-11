# Contributing

Start with a reproducible synthetic fixture or a small change to one module. Keep training and evaluation runs separate. Include units, random seeds, input provenance and any labelled outages.

Run the Python tests before proposing a change. For web changes, also run the Node dashboard test if Node is present. A pull request should describe the expected behaviour, the test that exercises it and any measured limitations. Keep generated experiments under runs/ unless a small reference fixture is explicitly required.
