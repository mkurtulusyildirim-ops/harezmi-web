# -*- coding: utf-8 -*-
"""Harezmi Jarvis - Merkezi Loglama Modulu"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIZINI = Path(__file__).parent.parent / "logs"
LOG_DIZINI.mkdir(parents=True, exist_ok=True)
LOG_DOSYASI = LOG_DIZINI / "harezmi.log"

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s"
LOG_TARIH_FORMAT = "%Y-%m-%d %H:%M:%S"


def _logger_olustur(isim="Harezmi"):
    logger = logging.getLogger(isim)
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)
    dosya_handler = RotatingFileHandler(
        LOG_DOSYASI, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    dosya_handler.setLevel(logging.DEBUG)
    dosya_handler.setFormatter(logging.Formatter(LOG_FORMAT, LOG_TARIH_FORMAT))
    logger.addHandler(dosya_handler)
    konsol_handler = logging.StreamHandler()
    konsol_handler.setLevel(logging.INFO)
    konsol_handler.setFormatter(logging.Formatter(LOG_FORMAT, LOG_TARIH_FORMAT))
    logger.addHandler(konsol_handler)
    return logger


logger = _logger_olustur()


def get_logger(isim):
    return logging.getLogger(f"Harezmi.{isim}")


def info(mesaj):
    logger.info(mesaj)


def debug(mesaj):
    logger.debug(mesaj)


def warning(mesaj):
    logger.warning(mesaj)


def error(mesaj, exc_info=False):
    logger.error(mesaj, exc_info=exc_info)


def critical(mesaj, exc_info=False):
    logger.critical(mesaj, exc_info=exc_info)
