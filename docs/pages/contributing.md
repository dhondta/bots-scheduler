# Contributing

Contributions are welcome, especially **new jobs** (see [*How to make a job*](howto.md)).

## Reporting issues

Open an issue on [GitHub](https://github.com/dhondta/bots-scheduler/issues) with the version of the application (`./bots-scheduler --version`), the exact command and its output, ideally with `--debug`.

## Security

Please do **not** report vulnerabilities in public issues. See the [security policy](https://github.com/dhondta/bots-scheduler/blob/main/SECURITY.md): report them privately through the repository's *Security* tab (*Report a vulnerability*).

Dependencies are monitored by Dependabot and audited with [pip-audit](https://github.com/pypa/pip-audit) by the `security` workflow (`.github/workflows/security.yml`), on every push and pull request to `main` and weekly.

## Project layout

Path | Content
--- | ---
`bots-scheduler` | launcher: options, virtual environment, start of the proxy and of the server
`src/core` | server: settings, datastore, scheduler, request handlers, authentication proxy and base class of the jobs
`src/jobs` | available jobs, one module per service
`src/static` | Web interface (Backbone.js)
`conf` | templates of the configuration files
`data` | data files used by the jobs
`tests` | tests, with sample jobs and a database created by version 1.3.0

!!! warning "Function `core.scheduler.run_job`"
    
    The jobs stored in the databases refer to this function. APScheduler deletes the jobs that it cannot restore, hence do not move or rename it without migrating them (see `src/core/datastore.py`).

## Testing

```sh
$ python3 -m venv venv && source venv/bin/activate
$ pip install -r requirements.txt -r requirements-server.txt pytest
$ pytest
```

The tests use SQLite. Those of the API and of the datastore can also run with an **empty** MySQL or PostgreSQL database (the driver, `pymysql` or `psycopg2-binary`, must be installed):

```sh
$ export TEST_DATABASE_URL="postgresql+psycopg2://user:password@localhost:5432/test"
$ pytest tests/test_api.py tests/test_datastore.py tests/test_server.py
```

The `build` workflow (`.github/workflows/tests.yml`) runs the tests with Python 3.10 to 3.13, on every push and pull request to `main`.

`tests/test_docs.py` checks the documentation: each job must have a section in `docs/pages/jobs`, titled with its name, the criticity of its job class and a valid request for the REST API. For a new job, copy the section of a similar one.

## Building this documentation

```sh
$ pip install -r docs/requirements.txt
$ mkdocs serve -f docs/mkdocs.yml          # live preview at http://127.0.0.1:8000
$ mkdocs build --strict -f docs/mkdocs.yml
```

Read the Docs builds the site from `.readthedocs.yaml` at the root of the repository.
