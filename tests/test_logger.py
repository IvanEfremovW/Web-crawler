import logging

import telegram_crawler.logger as logger_module


def test_setup_logging_configures_handlers(monkeypatch, tmp_path) -> None:
    recorded: dict[str, object] = {}

    class DummyFileHandler:
        def __init__(self, path, encoding=None):
            self.path = path
            self.encoding = encoding

    def fake_basic_config(**kwargs):
        recorded.update(kwargs)

    monkeypatch.setenv("LOG_DIR", str(tmp_path))
    monkeypatch.setattr(logger_module.logging, "basicConfig", fake_basic_config)
    monkeypatch.setattr(logger_module.logging, "FileHandler", DummyFileHandler)

    logger_module.setup_logging()

    assert tmp_path.exists()
    assert recorded["level"] == logging.INFO
    assert recorded["format"] == "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
    handlers = recorded["handlers"]
    assert len(handlers) == 2
    assert isinstance(handlers[1], DummyFileHandler)
    assert handlers[1].path == tmp_path / "app.log"
