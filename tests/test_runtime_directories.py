from pathlib import Path


def test_runtime_directories_are_created():
    from core.app_settings import DATA_DIR, HISTORY_DIR, LOG_DIR, LLM_CACHE_DIR, LOG_FILE

    expected = [
        DATA_DIR, HISTORY_DIR, LOG_DIR, LLM_CACHE_DIR,
        DATA_DIR / "exports", DATA_DIR / "jobs", DATA_DIR / "projects",
    ]
    for directory in expected:
        assert Path(directory).is_dir()
    assert LOG_FILE.parent.is_dir()
