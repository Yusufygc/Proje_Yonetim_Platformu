"""Controller metotları için ortak hata yönetimi dekoratörü.

Controller'lar aynı try/except iskeletini tekrarlıyordu ve her biri farklı istisna kümesini
yakalıyordu; yakalanmayan bir veritabanı hatası slot'tan sessizce kaçıp kullanıcıya hiçbir
şey göstermiyordu. Beklenen hata kümesi burada tek yerde tanımlanır.
"""
from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar, cast

from sqlalchemy.exc import SQLAlchemyError

from core.exceptions.base_exception import AppBaseException

P = ParamSpec("P")
R = TypeVar("R")

# İş kuralı ihlalleri: mesaj kullanıcıya olduğu gibi gösterilir.
BUSINESS_ERRORS: tuple[type[Exception], ...] = (AppBaseException, ValueError)
# Altyapı hataları: ayrıntı yalnızca loga yazılır, kullanıcıya genel mesaj gider.
INFRASTRUCTURE_ERRORS: tuple[type[Exception], ...] = (SQLAlchemyError, OSError)


def _user_message(exc: Exception) -> str:
    # str(AppBaseException) "[KOD] mesaj" biçimindedir; kod kullanıcıya gösterilmez.
    if isinstance(exc, AppBaseException):
        return exc.message
    return str(exc)


def reports_errors(message: str, fallback: Any = None) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Controller metodunu sarar; beklenen hatayı loglayıp `error_occurred` sinyaline iletir.

    Hata durumunda metot `fallback` döndürür. Beklenmeyen (programlama) hataları yakalanmaz;
    global istisna kancası bunları loga yazar ve kullanıcıya genel hata diyaloğu gösterir.

    Args:
        message: Altyapı hatasında kullanıcıya gösterilecek genel metin.
        fallback: Hata durumunda dönülecek değer (örn. `False`, `None`, `0`).
    """

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        logger = logging.getLogger(func.__module__)

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                return func(*args, **kwargs)
            except BUSINESS_ERRORS as exc:
                logger.warning("%s: %s", func.__qualname__, exc)
                _emit_error(args, _user_message(exc))
            except INFRASTRUCTURE_ERRORS as exc:
                logger.error("%s failed: %s", func.__qualname__, exc, exc_info=True)
                _emit_error(args, message)
            return cast(R, fallback)

        return wrapper

    return decorator


def _emit_error(args: tuple[Any, ...], text: str) -> None:
    controller = args[0]
    controller.error_occurred.emit(text)
