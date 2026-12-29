# Security policy

## Report a vulnerability

Please report security problems privately, not in a public issue. On the repository's GitHub page, open the **Security** tab and choose **Report a vulnerability**. Include the version, the steps to reproduce the problem, and what an attacker could do with it.

One person maintains this project, so response times are not guaranteed.

## Supported versions

Fixes go into the latest release only.

## What to know before you use it

- **The hooks run code from the repository.** After you run `install-hooks.py`, each commit runs the Python code in the checkout's `git-store/` folder. Anyone who can change that folder can run code on the machines of people who pull the change and commit. Install the hooks only in repositories you trust, and review changes to `git-store/` as you would any other code.
- **Git does not install the hooks when you clone.** Nothing from Fusitask runs until you run the installer or another of its scripts.
- **The hooks are not access control.** They check cards on the contributor's machine and can be skipped. Checks of permissions and comment authors on a shared server are planned but do not exist yet, so a comment's author name is not proof of who wrote it. Use your Git host's access rules to control who can push.
- **Everything you commit stays in Git history.** Do not put passwords, keys, or private personal data in cards. Deleting a card's text does not remove it from earlier commits.
