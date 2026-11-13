# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Comments on a bound top-level document.

Lists, creates and re-categorises the comments of one document. The two pieces
of payload shaping, reading a comment page from its collection envelope and
swapping a comment's category, are plain functions.
"""

from __future__ import annotations

from typing import cast

from ._document_runtime_state import DocumentRuntimeState
from ._generated.datahub.models.comment import Comment
from ._generated.datahub.models.comment_category_summary import CommentCategorySummary
from ._generated.datahub.types import UNSET, Unset
from ._service_utils import Page, collection_items, paginate, paginate_async, server_count
from .errors import DocumentNotFoundError, DocumentOperationError, ensure_datahub_success
from .handles import raw_get


def _comment_page(result: object) -> Page[Comment]:
    """Build one comment page from a generated collection payload.

    Args:
        result: Generated comment-collection payload, or ``None``.

    Returns:
        The page, empty when the payload carries no items.
    """
    if result is None:
        return Page(items=[])
    items = getattr(result, "items", UNSET)
    if isinstance(items, Unset):
        return Page(items=[])
    raw = cast(list[Comment], items)
    return Page(items=raw, total=server_count(result), consumed=len(raw))


def _comment_with_category(comment: Comment, *, category: str) -> Comment:
    """Return ``comment`` with only its category changed.

    The update endpoint treats every property except ``category`` as
    read-only (audit rule), so the body is the fetched comment with only the
    category swapped.

    Args:
        comment: The comment as the service returned it.
        category: The new comment category code.

    Returns:
        A new comment payload.
    """
    payload = comment.to_dict()
    payload["category"] = category
    return Comment.from_dict(payload)


class DocumentCommentOperations(DocumentRuntimeState):
    """Comment operations of a bound top-level document."""

    def list_comments(self, *, start: int = 0, limit: int = 50) -> list[Comment]:
        """List comments attached to the current document.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of comments to return.

        Returns:
            Generated comment payloads.
        """
        return self.list_comments_page(start=start, limit=limit).items

    def list_comments_page(self, *, start: int = 0, limit: int = 50) -> Page[Comment]:
        """List one page of comments, keeping the Data Hub's reported count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of comments to return.

        Returns:
            One page of generated comment payloads with the server's total.
        """
        # The comment walk was handed a bare list, so the collection
        # envelope never reached the paginator and a page the server clamped
        # short of the requested limit ended the search for a comment.
        result = ensure_datahub_success(
            self.datahub_api.get_record_comments(
                object_type_name=self.document_type,
                object_id=self.document_id,
                start=start,
                limit=limit,
            )
        )
        return _comment_page(result)

    def create_comment(self, *, text: str, category: str = "GENERAL") -> list[Comment]:
        """Create a comment on the current document.

        Args:
            text: Comment body text.
            category: VI comment category code.

        Returns:
            The refreshed comment list.
        """
        ensure_datahub_success(
            self.datahub_api.create_document_comment(
                object_type_name=self.document_type,
                object_id=self.document_id,
                body=Comment(category=category, detail=text),
            )
        )
        return self.list_comments()

    async def create_comment_async(self, *, text: str, category: str = "GENERAL") -> list[Comment]:
        """Asynchronously create a comment on the current document.

        Args:
            text: Comment body text.
            category: VI comment category code.

        Returns:
            The refreshed comment list.
        """
        ensure_datahub_success(
            await self.datahub_api.create_document_comment_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
                body=Comment(category=category, detail=text),
            )
        )
        return await self.list_comments_async()

    async def list_comments_async(self, *, start: int = 0, limit: int = 50) -> list[Comment]:
        """Asynchronously list comments attached to the current document.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of comments to return.

        Returns:
            Generated comment payloads.
        """
        return (await self.list_comments_page_async(start=start, limit=limit)).items

    async def list_comments_page_async(self, *, start: int = 0, limit: int = 50) -> Page[Comment]:
        """Async variant of :meth:`list_comments_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of comments to return.

        Returns:
            One page of generated comment payloads with the server's total.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_record_comments_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
                start=start,
                limit=limit,
            )
        )
        return _comment_page(result)

    def update_comment_category(self, *, comment_id: int, category: str) -> Comment:
        """Change the category of one existing comment.

        Pages through the document's comments to find the one with
        ``comment_id``, then sends it back with only the category changed. The
        service accepts an optional ``If-Match`` on this update and answers
        412 when it does not match; the SDK does not send one, so two callers
        re-categorising the same comment are last-writer-wins.

        Args:
            comment_id: Identifier of the comment to re-categorize.
            category: New comment category code.

        Returns:
            The updated generated comment payload.

        Raises:
            DocumentNotFoundError: If no comment with ``comment_id`` exists on
                the document.
        """
        existing = self._find_comment(comment_id)
        updated = ensure_datahub_success(
            self.datahub_api.update_comment(
                object_type_name=self.document_type,
                object_id=self.document_id,
                body=_comment_with_category(existing, category=category),
            )
        )
        if updated is None:
            raise DocumentOperationError("Comment update returned no payload")
        return cast(Comment, updated)

    async def update_comment_category_async(self, *, comment_id: int, category: str) -> Comment:
        """Asynchronously change the category of one existing comment.

        The update is sent without ``If-Match``, as in
        :meth:`update_comment_category`, so it is last-writer-wins.

        Args:
            comment_id: Identifier of the comment to re-categorize.
            category: New comment category code.

        Returns:
            The updated generated comment payload.

        Raises:
            DocumentNotFoundError: If no comment with ``comment_id`` exists on
                the document.
        """
        existing = await self._find_comment_async(comment_id)
        updated = ensure_datahub_success(
            await self.datahub_api.update_comment_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
                body=_comment_with_category(existing, category=category),
            )
        )
        if updated is None:
            raise DocumentOperationError("Comment update returned no payload")
        return cast(Comment, updated)

    def _find_comment(self, comment_id: int) -> Comment:
        for comment in paginate(
            lambda start, limit: self.list_comments_page(start=start, limit=limit),
            page_size=50,
            id_of=lambda item: raw_get(item, "id"),
            label="document comments",
        ):
            if raw_get(comment, "id") == comment_id:
                return comment
        raise DocumentNotFoundError(
            f"Comment {comment_id} was not found on {self.document_type}/{self.document_id}"
        )

    async def _find_comment_async(self, comment_id: int) -> Comment:
        async def _page(start: int, limit: int) -> Page[Comment]:
            return await self.list_comments_page_async(start=start, limit=limit)

        async for comment in paginate_async(
            _page,
            page_size=50,
            id_of=lambda item: raw_get(item, "id"),
            label="document comments",
        ):
            if raw_get(comment, "id") == comment_id:
                return comment
        raise DocumentNotFoundError(
            f"Comment {comment_id} was not found on {self.document_type}/{self.document_id}"
        )

    def list_comment_categories(self) -> list[CommentCategorySummary]:
        """List the comment categories in use on the document with their counts.

        Returns:
            Generated category-summary payloads.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_comment_categories(
                object_type_name=self.document_type,
                object_id=self.document_id,
            )
        )
        return cast(list[CommentCategorySummary], collection_items(result))

    async def list_comment_categories_async(self) -> list[CommentCategorySummary]:
        """Asynchronously list the comment categories in use on the document.

        Returns:
            Generated category-summary payloads.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_comment_categories_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
            )
        )
        return cast(list[CommentCategorySummary], collection_items(result))
