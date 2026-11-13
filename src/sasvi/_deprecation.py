# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One way to deprecate a public name, with the release that removes it.

Every deprecated alias in the handwritten SDK goes through :func:`deprecated`
(or :func:`register_deprecation` for a site a decorator cannot wrap, such as a
property or a keyword argument). Both record the alias in a registry when the
module is imported, and ``tests/test_deprecation.py`` fails once
``sasvi.__version__`` reaches an entry's ``removed_in``, so the release that
promised the removal cannot ship the alias.
"""

from __future__ import annotations

import functools
import inspect
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar, cast

_F = TypeVar("_F", bound=Callable[..., Any])


@dataclass(frozen=True)
class Deprecation:
    """One deprecated public name.

    Attributes:
        name: Qualified name of the deprecated callable or attribute.
        since: Release that deprecated it.
        removed_in: Release that deletes it.
        replacement: What a caller uses instead.
    """

    name: str
    since: str
    removed_in: str
    replacement: str

    def message(self, display: str | None = None) -> str:
        """Return the text of the warning a caller sees.

        Args:
            display: Name to show in place of the registry name.

        Returns:
            The warning text, with both versions and the replacement.
        """
        return (
            f"{display or self.name} is deprecated since sasvi {self.since} and will be "
            f"removed in {self.removed_in}; use {self.replacement}"
        )

    def warn(self, *, stacklevel: int = 2) -> None:
        """Emit the ``DeprecationWarning`` for this entry.

        Args:
            stacklevel: Frames between this call and the code to blame. The
                default of 2 blames the caller of the function that calls
                ``warn``.
        """
        warnings.warn(self.message(), DeprecationWarning, stacklevel=stacklevel + 1)


_REGISTRY: dict[str, Deprecation] = {}


def registered_deprecations() -> tuple[Deprecation, ...]:
    """Return every deprecation recorded by the modules imported so far.

    Returns:
        The recorded entries, sorted by name.
    """
    return tuple(_REGISTRY[name] for name in sorted(_REGISTRY))


def _record(name: str, *, since: str, removed_in: str, replacement: str) -> Deprecation:
    entry = Deprecation(name=name, since=since, removed_in=removed_in, replacement=replacement)
    _REGISTRY[name] = entry
    return entry


def deprecated(*, since: str, removed_in: str, replacement: str) -> Callable[[_F], _F]:
    """Mark a function, a method or a coroutine function as deprecated.

    The wrapped callable emits one ``DeprecationWarning`` per call, attributed
    to the caller's file and line, then runs unchanged. It carries
    ``__deprecated__ = (since, removed_in, replacement)``.

    Args:
        since: Release that deprecated the callable, such as ``"0.1.0"``.
        removed_in: Release that deletes it, such as ``"0.3.0"``.
        replacement: What a caller uses instead, as it would be typed.

    Returns:
        A decorator that keeps the callable's signature and sync or async kind.
    """

    def decorate(function: _F) -> _F:
        name = f"{function.__module__}.{function.__qualname__}"
        entry = _record(name, since=since, removed_in=removed_in, replacement=replacement)
        message = entry.message(f"{function.__qualname__}()")

        wrapper: Callable[..., Any]
        if inspect.iscoroutinefunction(function):

            @functools.wraps(function)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                # Stacklevel=2 is the frame that awaits this coroutine,
                # so the warning names the caller's line, and the default
                # filters (which show a DeprecationWarning only when it is
                # attributed to __main__) can show it.
                warnings.warn(message, DeprecationWarning, stacklevel=2)
                return await function(*args, **kwargs)

            wrapper = async_wrapper
        else:

            @functools.wraps(function)
            def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
                warnings.warn(message, DeprecationWarning, stacklevel=2)
                return function(*args, **kwargs)

            wrapper = sync_wrapper

        setattr(wrapper, "__deprecated__", (since, removed_in, replacement))  # noqa: B010
        return cast(_F, wrapper)

    return decorate


def register_deprecation(
    name: str, *, since: str, removed_in: str, replacement: str
) -> Deprecation:
    """Record a deprecated name that a decorator cannot wrap.

    Call it at module level, next to the property or the function that reads
    the deprecated keyword argument, and call :meth:`Deprecation.warn` on the
    result where the name is used. The entry is in the registry as soon as the
    module is imported, so the removal test sees it without exercising the site.

    Args:
        name: Qualified name of the deprecated attribute or argument.
        since: Release that deprecated it.
        removed_in: Release that deletes it.
        replacement: What a caller uses instead.

    Returns:
        The recorded entry.
    """
    # The six property deprecations reached the registry on their
    # first read, so the removal guard, which runs after importing every module,
    # could not see them in a gate run and would have let their release ship.
    return _record(name, since=since, removed_in=removed_in, replacement=replacement)


def warn_deprecated(
    name: str, *, since: str, removed_in: str, replacement: str, stacklevel: int = 2
) -> None:
    """Warn about a deprecated name that a decorator cannot wrap.

    Prefer :func:`register_deprecation` at module level: an entry this function
    records reaches the registry on the first call, so the removal test sees it
    only if some test exercises the site.

    Args:
        name: Qualified name of the deprecated attribute or argument.
        since: Release that deprecated it.
        removed_in: Release that deletes it.
        replacement: What a caller uses instead.
        stacklevel: Frames between this call and the code to blame. The
            default of 2 blames the caller of the function that calls
            ``warn_deprecated``.
    """
    entry = _record(name, since=since, removed_in=removed_in, replacement=replacement)
    entry.warn(stacklevel=stacklevel + 1)


__all__ = [
    "Deprecation",
    "deprecated",
    "register_deprecation",
    "registered_deprecations",
    "warn_deprecated",
]
