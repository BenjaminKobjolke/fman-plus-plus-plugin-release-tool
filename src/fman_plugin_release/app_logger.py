"""The one place that writes output. Everything else calls AppLogger."""

import logging
import sys


class AppLogger:
    @staticmethod
    def configure(verbose: bool = False) -> None:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        root = logging.getLogger("fman_plugin_release")
        root.handlers = [handler]
        root.setLevel(logging.DEBUG if verbose else logging.INFO)
        root.propagate = False

    @staticmethod
    def get(name: str) -> logging.Logger:
        return logging.getLogger(name)
