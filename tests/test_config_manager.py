"""Tests for app.config_manager."""

import os
from pathlib import Path

import pytest

from app.config_manager import (
    ENV_PATH,
    mask_secret,
    read_env_file,
    save_env_file,
)


def test_mask_secret():
    assert mask_secret("") == "(not set)"
    assert mask_secret("abcd") == "••••"
    assert mask_secret("abcdefghij") == "abcd••ghij"


def test_save_and_read_env_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    monkeypatch.setattr("app.config_manager.ENV_PATH", env_file)
    monkeypatch.chdir(tmp_path)

    save_env_file({"GROK_API_KEY": "test-key", "AI_PROVIDER": "mock"})
    data = read_env_file()
    assert data["GROK_API_KEY"] == "test-key"
    assert data["AI_PROVIDER"] == "mock"
    assert os.getenv("GROK_API_KEY") == "test-key"
