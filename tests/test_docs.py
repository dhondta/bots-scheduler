"""Tests for the examples of the documentation, so that it stays consistent with the available jobs."""
import json
import pytest
import re
from core.scheduler import CronTrigger, get_available_jobs, import_class
from pathlib import Path

ROOT = Path(__file__).parent.parent
PAGES = [ROOT / "README.md"] + sorted((ROOT / "docs" / "pages").rglob("*.md"))


def blocks(language):
    """List the code blocks in a language, some of them being indented in an admonition."""
    for page in PAGES:
        for indent, code in re.findall(r"^( *)```%s\n(.*?)^ *```" % language, page.read_text(encoding="utf-8"),
                                       re.M | re.S):
            yield page.name, re.sub("^" + indent, "", code, flags=re.M)


def test_criticity_is_documented():
    text = "".join(p.read_text(encoding="utf-8") for p in PAGES if p.parent.name == "jobs")
    for section in text.split("\n### ")[1:]:
        for job in get_available_jobs():
            if section.split("\n")[0] == job['job_class_name']:
                assert "\n**Criticity**: %s" % job['criticity'] in section, job['job_class_name']


def requests():
    for page, code in blocks("json"):
        yield page, json.loads(code)


def test_every_job_is_documented():
    text = "".join(p.read_text(encoding="utf-8") for p in PAGES if p.parent.name == "jobs")
    examples = {body['job_class_string'] for _, body in requests()}
    for job in get_available_jobs():
        if job['job_class_string'].startswith("jobs."):
            assert "\n### %s\n" % job['job_class_name'] in text
            assert job['job_class_string'] in examples


@pytest.mark.parametrize("page,body", requests())
def test_requests(page, body):
    arguments, given = import_class(body['job_class_string']).meta_info()['arguments'], body['pub_args']
    CronTrigger(**{k: v for k, v in body.items() if k not in ["name", "job_class_string", "pub_args"]})
    if [a['type'] for a in arguments] == ["list"]:
        return
    assert len([a for a in arguments if not a.get('optional')]) <= len(given) <= len(arguments)
    for argument, value in zip(arguments, given):
        assert isinstance(value, int if argument['type'] == "range" else str)
        if argument['type'] == "range":
            assert argument['min'] <= value <= argument['max']


def test_python_examples():
    examples = [(page, code) for page, code in blocks("python") if "[...]" not in code and "..." not in code]
    assert len(examples) > 30
    for page, code in examples:
        if not code.startswith("'arguments'"):
            compile(code, page, "exec")


def test_criticity_in_the_overview():
    text = (ROOT / "docs" / "pages" / "jobs.md").read_text(encoding="utf-8")
    for job in get_available_jobs():
        name = job['job_class_string'].replace("jobs.", "", 1)
        if job['job_class_string'].startswith("jobs.") and not name.startswith("risk."):
            assert re.search(r"`%s` \| %s( \*)? \|" % (re.escape(name), job['criticity']), text), name
