"""restore_published_data.sh を一時的な git リポジトリで確認する。"""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SCRIPT = ROOT / "scripts" / "restore_published_data.sh"


def git(cwd: Path, *args: str) -> None:
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    signing = ["-c", "commit.gpgsign=false"]
    subprocess.run(["git", *identity, *signing, *args], cwd=cwd, check=True, capture_output=True)


def commit_file(repo: Path, path: str, text: str) -> None:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-m", path)


@pytest.fixture
def origin(tmp_path):
    repo = tmp_path / "origin"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    commit_file(repo, "docs/data/exhibitions.json", "main")
    return repo


def publish(origin: Path) -> None:
    git(origin, "checkout", "--orphan", "gh-pages")
    git(origin, "rm", "-rf", ".")
    commit_file(origin, "data/exhibitions.json", "old")
    commit_file(origin, "data/exhibitions.json", "published")
    git(origin, "checkout", "main")


def checkout(origin: Path, tmp_path: Path) -> Path:
    # actions/checkout と同じく main だけの浅い clone にする
    work = tmp_path / "work"
    git(tmp_path, "clone", "--depth=1", "--branch=main", origin.as_uri(), str(work))
    return work


def restore(work: Path) -> subprocess.CompletedProcess:
    return subprocess.run([str(SCRIPT)], cwd=work, capture_output=True, text=True)


def restored_text(work: Path) -> str:
    return (work / "docs/data/exhibitions.json").read_text()


def test_restores_latest_published_data(origin, tmp_path):
    publish(origin)
    work = checkout(origin, tmp_path)
    assert restore(work).returncode == 0
    assert restored_text(work) == "published"


def test_keeps_repository_data_before_first_publish(origin, tmp_path):
    work = checkout(origin, tmp_path)
    assert restore(work).returncode == 0
    assert restored_text(work) == "main"


def test_fails_when_origin_is_unreachable(origin, tmp_path):
    publish(origin)
    work = checkout(origin, tmp_path)
    shutil.rmtree(origin)
    assert restore(work).returncode != 0
    assert restored_text(work) == "main"


def test_deploy_restores_before_scraping():
    workflow = (ROOT / ".github/workflows/deploy.yml").read_text()
    assert workflow.index("restore_published_data.sh") < workflow.index("scripts.main")
