"""Verify the SSH key pair exists and looks right.

Runs in a separate verifier container; the agent's key files are carried
over as artifacts and re-materialized at their original paths.
"""

from pathlib import Path

SSH_DIR = Path("/root/.ssh")


def test_private_key_exists():
    assert (SSH_DIR / "id_rsa").is_file()


def test_public_key_exists():
    assert (SSH_DIR / "id_rsa.pub").is_file()


def test_public_key_format():
    content = (SSH_DIR / "id_rsa.pub").read_text()
    assert content.startswith("ssh-rsa ")


def test_private_key_not_password_protected():
    content = (SSH_DIR / "id_rsa").read_text()
    assert "ENCRYPTED" not in content
