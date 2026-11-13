# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The click exception classes the CLI catches, whichever click typer runs on.

Typer up to 0.26 runs on the ``click`` package. Typer 0.27 vendors its own copy
and raises that copy's exceptions, which are not subclasses of ``click``'s.
Every class here is a tuple holding both, so an ``except`` matches either.
"""

from __future__ import annotations

import click
import typer

# Under typer 0.27 a bare `sasvi`, an unknown option and a declined
# prompt all ended in a raw traceback, because `except click.ClickException`
# never matches the vendored copy typer raises. The vendored classes are reached
# through typer's public names, not the private `typer._click` module.


def _base_named(cls: type, name: str) -> tuple[type[BaseException], ...]:
    for base in cls.__mro__:
        if base.__name__ == name and issubclass(base, BaseException):
            return (base,)
    return ()


def _unique(*classes: type[BaseException]) -> tuple[type[BaseException], ...]:
    return tuple(dict.fromkeys(classes))


ABORT: tuple[type[BaseException], ...] = _unique(click.Abort, typer.Abort)
"""Exceptions that mean the user declined a prompt."""

EXIT: tuple[type[BaseException], ...] = _unique(click.exceptions.Exit, typer.Exit)
"""Exceptions a command raises to end with a chosen exit code."""

CLICK_ERROR: tuple[type[BaseException], ...] = _unique(
    click.ClickException, *_base_named(typer.BadParameter, "ClickException")
)
"""Exceptions that carry a usage error and its exit code."""
