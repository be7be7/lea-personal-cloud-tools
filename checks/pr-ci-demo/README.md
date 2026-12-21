# Isolated PR and CI demo

This neighboring example verifies the branch, draft pull request, and remote CI path without running the repository utility.

Run with Python 3.9 or later:

```
python checks/pr-ci-demo/check_demo.py
```

Five tests create synthetic HTML pages in a temporary directory, check valid pages and representative failures, and clean up their own temporary files. They do not read or modify the real index.html or privacy.html, access cloud storage, use application credentials, or fetch external links.

The proposed workflow runs only this demo on Linux and Windows. It uses a pinned official checkout with credential persistence disabled and read-only contents permission. It has no deployment step. Changes remain on the test branch until a separate review and explicit merge decision.
