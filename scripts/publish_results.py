import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run(args: list[str], cwd: Path | None = None, quiet: bool = False) -> None:
    subprocess.run(
        args,
        cwd=cwd,
        check=True,
        stdout=subprocess.DEVNULL if quiet else None,
    )


def publish_latest(remote: str = "origin") -> None:
    """把最新的 outputs/report_*.md 推送到远程的 results 分支。"""
    os.chdir(ROOT)

    reports = sorted(
        Path("outputs").glob("report_*.md"),
        key=lambda path: path.stat().st_mtime,
    )
    if not reports:
        raise SystemExit("没有找到 outputs/report_*.md，请先运行 python main.py")
    report = reports[-1]

    worktree = Path(tempfile.mkdtemp(prefix="teammate-results-"))
    branch = f"results-{os.getpid()}"
    try:
        subprocess.run(
            ["git", "fetch", remote, "results"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        has_results = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet",
             f"refs/remotes/{remote}/results"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode == 0

        if has_results:
            _run(["git", "worktree", "add", "--detach",
                  str(worktree), f"{remote}/results"])
        else:
            _run(["git", "worktree", "add", "--detach",
                  str(worktree), "HEAD"])
            _run(["git", "checkout", "--orphan", branch], cwd=worktree)
            _run(["git", "rm", "-rf", "."], cwd=worktree, quiet=True)

        (worktree / "reports").mkdir(exist_ok=True)
        shutil.copy2(report, worktree / "reports" / report.name)
        _run(["git", "add", "reports"], cwd=worktree)

        if subprocess.run(
            ["git", "diff", "--cached", "--quiet"], cwd=worktree
        ).returncode != 0:
            _run(["git", "commit", "-m", f"report: {report.name}"], cwd=worktree)
            _run(["git", "push", remote, "HEAD:results"], cwd=worktree)
            print(f"已推送 {report.name} 到 {remote}/results")
        else:
            print("报告没有变化，跳过")
    finally:
        subprocess.run(
            ["git", "worktree", "remove", "--force", str(worktree)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        shutil.rmtree(worktree, ignore_errors=True)
        subprocess.run(
            ["git", "branch", "-D", branch],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


if __name__ == "__main__":
    import sys

    publish_latest(sys.argv[1] if len(sys.argv) > 1 else "origin")
