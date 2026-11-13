# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The exception a CLI command raises to stop with a chosen exit code.

It lives apart from ``errors`` so that ``output`` can raise it:
``errors`` imports ``output`` to render, and the reverse import would be a cycle.
"""

from __future__ import annotations


class CLIAbort(Exception):
    """Raised by CLI command bodies to terminate with a specific exit code.

    Args:
        message: Human-readable description shown to the user.
        exit_code: POSIX-style exit code.
        hint: Optional follow-up suggestion shown below the error.
        status: HTTP status behind the failure, when there is one.
    """

    def __init__(
        self,
        message: str,
        *,
        exit_code: int = 1,
        hint: str | None = None,
        status: int | None = None,
    ) -> None:
        """Initialize the abort with a message, exit code, and optional hint.

        Args:
            message: Human-readable description shown to the user.
            exit_code: POSIX-style exit code.
            hint: Optional follow-up suggestion shown below the error.
            status: HTTP status behind the failure, when there is one.
        """
        super().__init__(message)
        self.message = message
        self.exit_code = exit_code
        self.hint = hint
        self.status = status
