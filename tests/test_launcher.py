"""Tests for the maintenance commands and the validation of the options, run in a copy of the project."""
import os
import pytest
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def launch(tmp_path):
    shutil.copy(os.path.join(ROOT, "bots-scheduler"), tmp_path)
    os.mkdir(tmp_path / "conf")
    os.makedirs(tmp_path / "src" / "core")
    for f in ["__init__.py", "organization.py"]:
        shutil.copy(os.path.join(ROOT, "src", "core", f), tmp_path / "src" / "core")
    for f in ["db.ini.template", "organization.ini.template", "smtp.ini.template"]:
        shutil.copy(os.path.join(ROOT, "conf", f), tmp_path / "conf")

    def _run(*args, code=0):
        p = subprocess.run([sys.executable, "bots-scheduler"] + list(args), cwd=tmp_path, capture_output=True,
                           text=True, timeout=60)
        assert p.returncode == code, p.stdout + p.stderr
        return p.stdout + p.stderr
    _run.path = tmp_path
    return _run


def test_reset_on_fresh_clone(launch):
    launch("reset")
    for f in ["db.ini", "organization.ini", "smtp.ini"]:
        assert (launch.path / "conf" / f).read_text() == (launch.path / "conf" / (f + ".template")).read_text()
    assert os.listdir(launch.path / "data") == []


def test_clean(launch):
    (launch.path / "conf" / "db.ini").write_text("[custom]\ndbms = sqlite\nfile_path = custom.db\n")
    (launch.path / "custom.db").touch()
    (launch.path / ".venv").mkdir()
    (launch.path / "data").mkdir()
    (launch.path / "data" / "ips.txt").touch()
    launch("clean", "--db-profile", "custom")
    assert not (launch.path / "custom.db").exists() and os.listdir(launch.path / "data") == []
    assert (launch.path / ".venv").exists()
    # the existing configuration is kept
    launch("reset", "--db-profile", "custom")
    assert "custom.db" in (launch.path / "conf" / "db.ini").read_text()
    assert not (launch.path / ".venv").exists()


def test_bad_profiles(launch):
    assert "does not exist" in launch("run", "--db-profile", "unknown", code=1)
    (launch.path / "conf" / "db.ini").write_text("[custom]\nfile_path = custom.db\n")
    assert "should have 'dbms' defined" in launch("run", "--db-profile", "custom", code=1)


def test_bad_organization(launch):
    (launch.path / "conf" / "organization.ini").write_text("[organization]\nsectors = magic\n")
    output = launch("run", code=1)
    assert "bad sector 'magic'" in output and "healthcare" in output
    assert not (launch.path / ".venv").exists()  # checked before the long operations


@pytest.mark.parametrize("uid, hint", [(1000, "-m pip install -r requirements.txt"), (0, "without sudo")])
def test_missing_requirement(launch, uid, hint):
    # simulates the user and the missing package, e.g. with sudo when it is only installed for the normal user
    code = "import os, runpy, sys; os.geteuid = lambda: %d; sys.modules['tinyscript'] = None; " \
           "runpy.run_path('bots-scheduler', run_name='__main__')" % uid
    p = subprocess.run([sys.executable, "-c", code], cwd=launch.path, capture_output=True, text=True, timeout=60)
    assert p.returncode == 1 and hint in p.stderr and "Traceback" not in p.stderr
