# app/push_to_github.py
"""
Entry point that wires the `RemoteClient` together.
"""

from pathlib import Path
import os
import argparse
import json
from typing import Optional
from nbchat.core.remote import RemoteClient, REPO_NAME

def main() -> None:
    """Create/attach the remote, pull, commit and push.

    The script accepts an optional ``--repo`` argument or the
    ``NEW_REPO`` environment variable.  If neither is supplied the default
    :data:`~nbchat.core.config.REPO_NAME` is used.
    """
    parser = argparse.ArgumentParser(description="Push local repo to GitHub")
    parser.add_argument("--repo", help="GitHub repository name (overrides default)")
    # Use parse_known_args to ignore any extraneous arguments (e.g., Jupyter kernel flags)
    args, _ = parser.parse_known_args()

    # Prefer CLI argument, otherwise environment variable, otherwise config default
    repo_name = args.repo or os.getenv("NEW_REPO") or REPO_NAME

    client = RemoteClient(Path(__file__).resolve().parent.parent)  # repo root

    # 1. Ensure the GitHub repo exists
    repo = client.ensure_repo(repo_name)
    # 2. Attach or re‑attach the HTTPS remote
    client.attach_remote(repo_name)

    # 3. Pull latest changes (fetch + pull with optional rebase)
    client.fetch()
    client.pull(rebase=rebase)

    # 4. Write .gitignore (if not present)
    client.write_gitignore()

    # 5. Commit all changes with a default message if nothing provided
    commit_msg = commit_message or "Auto commit"
    client.commit_all(commit_msg)

    # 6. Ensure we are on the main branch and set upstream
    if "main" not in [b.name for b in client.repo.branches]:
        client.repo.git.checkout("-b", "main")
    else:
        client.repo.git.checkout("main")
    client.repo.git.reset("--hard")
    client.ensure_main_branch()

    # 7. Push to GitHub
    client.push()
    return json.dumps({"status": "success", "repo": repo.full_name})

    if __name__ == "__main__":
        # When run as a script, call main() which internally uses the
        # refactored logic.
        main()

# ---------------------------------------------------------------------------
# Tool Definition
# ---------------------------------------------------------------------------
def push_to_github(repo_name: Optional[str] = None,
                    commit_message: Optional[str] = None,
                    rebase: bool = False) -> str:
    """Push the local repository to GitHub.

    Parameters
    ----------
    repo_name:
        The GitHub repository name. If omitted, the default from
        :data:`~nbchat.core.config.REPO_NAME` is used.
    commit_message:
        Commit message for the auto commit. Defaults to ``"Auto commit"``.
    rebase:
        Whether to rebase during pull. Defaults to ``False`` to mirror
        the original behaviour.

    Returns
    -------
    str
        JSON string with ``status`` and ``repo`` keys. On failure a JSON
        object containing an ``error`` key is returned.
    """
    try:
        return _push_to_github_impl(repo_name, commit_message, rebase)
    except Exception as exc:  # pragma: no cover - defensive
        return json.dumps({"error": str(exc)})

def _push_to_github_impl(repo_name: Optional[str],
                          commit_message: Optional[str],
                          rebase: bool) -> str:
    # Internal helper to avoid exposing the implementation in the
    # tool's signature.
    client = RemoteClient(Path(__file__).resolve().parent.parent)
    repo = client.ensure_repo(repo_name)
    client.attach_remote(repo_name)
    client.fetch()
    client.pull(rebase=rebase)
    client.write_gitignore()
    client.commit_all(commit_message or "Auto commit")
    if "main" not in [b.name for b in client.repo.branches]:
        client.repo.git.checkout("-b", "main")
    else:
        client.repo.git.checkout("main")
    client.repo.git.reset("--hard")
    client.ensure_main_branch()
    client.push()
    return json.dumps({"status": "success", "repo": repo.full_name})

func = push_to_github
name = "push_to_github"
description = """Push the current local repository to GitHub.
Accepts an optional repository name, commit message, and rebase flag. Returns a JSON status."""

# Explicit schema to enforce correct types (bool for rebase)
schema = {
    "parameters": {
        "type": "object",
        "properties": {
            "repo_name": {"type": "string"},
            "commit_message": {"type": "string"},
            "rebase": {"type": "boolean"},
        },
        "required": [],
    }
}

__all__ = ["push_to_github", "func", "name", "description"]