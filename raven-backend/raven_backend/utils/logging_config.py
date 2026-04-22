import logging
import os

# PHI hygiene: do NOT log report text, patient identifiers, or full LLM
# responses (which contain report-derived extractions). Log lengths,
# field names, validation status, and timing only. See SECURITY.md.


def setup_logger(name: str) -> logging.Logger:
    """Create a logger that writes to stdout by default and optionally to a file.

    Stdout is the 12-factor default so container log drivers see everything.
    Set the LOG_FILE env var to a path to also mirror DEBUG-level logs to
    that file (useful for local development); leaving it unset keeps the
    filesystem clean.
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    logger.addHandler(console_handler)

    log_file = os.getenv("LOG_FILE")
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging.DEBUG)
        logger.addHandler(file_handler)

    return logger
