# Contributing to Fusitask

Bug reports, questions, and changes are welcome. Everyone who takes part follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ask or report

- Ask questions in [GitHub Discussions](https://github.com/vitekn/fusitask/discussions).
- Report bugs and suggest ideas in [GitHub Issues](https://github.com/vitekn/fusitask/issues).
- Report security problems privately, as [SECURITY.md](SECURITY.md) describes.

## Before you write code

Open an issue first for a new field, link type, or hook behavior, so we can agree on the design. A small fix needs no issue.

## Set up and test

You need Git and Python 3.10 or newer, and nothing else to install. Fork the repository on GitHub, then clone your fork and run the unit tests:

```sh
git clone https://github.com/<your-account>/fusitask.git
cd fusitask
PYTHONPATH=product/git-store/fusitask/src python3 -m unittest discover -s tests -v
```

On Windows, turn on Developer Mode and run `git config --global core.symlinks true` before you clone, because the repository holds symbolic links. Run the commands in Git Bash, with `py -3` instead of `python3`.

GitHub Actions checks the types of every pull request. To check them yourself, install mypy in a virtual environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install mypy
.venv/bin/python -m mypy --config-file product/git-store/pyproject.toml
```

On Debian and Ubuntu, this needs the `python3-venv` package. On Windows, the path is `.venv/Scripts/python`.

## Open a pull request

1. Create a branch from `main` in your fork.
2. Make one change in the style of the code around it, with a test for it. When behavior changes, update the guides and the [technical specification](docs/technical-specification.md) too.
3. When users would notice the change, add a line under `Unreleased` in [CHANGELOG.md](CHANGELOG.md).
4. Open the pull request. Say what changes for users and how you tested it.

GitHub Actions then runs the unit tests and the end-to-end tests on Linux, Windows, and macOS, checks the types, and checks the cards in `task-tracking/`. The [development guide](docs/development.md) shows how to run each of these yourself, and describes the repository layout.

Leave `task-tracking/` unchanged. It is the project's own tracker, and the maintainer creates a card there for accepted work, with a link to your issue. Cards from several forks would get the same numbers, and only `git publish` renumbers them.

Contributions are accepted under the project's [MIT License](LICENSE).

## What happens next

One person reviews every pull request, so there is no promised response time. A change is declined when it has no test, combines several changes, or conflicts with the [technical specification](docs/technical-specification.md).

## Work done with AI agents

Work done with AI agents is welcome, and [AGENTS.md](AGENTS.md) holds their instructions. If you open the pull request, you understand the change, have tested it, and answer for it.
