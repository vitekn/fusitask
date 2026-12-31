# Fusitask product

Check out a Fusitask release tag, then open this directory in that checkout. It contains the product for that version.

To create a tracker repository, run `python3 product/ship_product.py <destination>` from the checkout, with an empty or missing destination folder. It copies the tools to `git-store/` and the starter tracker to `tracking/`, and adds a README that sets up the repository, installs the commit hooks, and mounts the tracker as a submodule in other repositories. An organization usually keeps one tracker repository. To embed a tracker in an existing repository instead, move the shipped `git-store/` and `tracking/` to its Git root, add `__pycache__/` to its `.gitignore`, and install with `python3 git-store/install-hooks.py --tracking-root tracking`. To upgrade an embedded tracker, ship the new release to an empty folder, replace `git-store/` with its copy, run the install command again, and commit this without card edits.

- [Git store](git-store/README.md) provides the Python package, the commit hooks, and the scripts. The [starter guide](git-store/starter/README.md) creates the first project in a tracker.
- Browser viewer releases will include `viewer/index.html` and its prebuilt assets. Open that file and select your tracking checkout.
