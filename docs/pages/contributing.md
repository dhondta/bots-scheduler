# Contributing

Contributions are welcome, especially **new jobs** (see [*How to make a job*](howto.md)).

## Reporting issues

Open an issue on [GitHub](https://github.com/dhondta/bots-scheduler/issues) with the version of the application (`./bots-scheduler --version`), the exact command and its output, ideally with `--debug`.

## Security

Please do **not** report vulnerabilities in public issues. See the [security policy](https://github.com/dhondta/bots-scheduler/blob/master/SECURITY.md): report them privately through the repository's *Security* tab (*Report a vulnerability*).

Dependencies are monitored by Dependabot and audited with [pip-audit](https://github.com/pypa/pip-audit) by the `security` workflow (`.github/workflows/security.yml`), on every push and pull request to `master` and weekly.

## Testing

```sh
$ python3 -m venv venv && source venv/bin/activate
$ pip install -r requirements.txt -r requirements-server.txt pytest
$ pip install --no-deps ndscheduler==0.3.0
$ pytest
```

NdScheduler is installed without its dependencies, as it pins versions of 2015 that do not run with the supported versions of Python. `core/compat.py` makes it work with the maintained ones.

The `build` workflow (`.github/workflows/tests.yml`) runs the tests with Python 3.10 to 3.13, on every push and pull request to `master`.

## Building this documentation

```sh
$ pip install -r docs/requirements.txt
$ mkdocs serve -f docs/mkdocs.yml          # live preview at http://127.0.0.1:8000
$ mkdocs build --strict -f docs/mkdocs.yml
```

Read the Docs builds the site from `.readthedocs.yaml` at the root of the repository.
