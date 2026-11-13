# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.score_rep import ScoreRep


T = TypeVar("T", bound="AlertRescoreResult")


@_attrs_define
class AlertRescoreResult:
    """A rescore result.

    Attributes:
        alert_id (str | Unset):
        score (ScoreRep | Unset): A score representation.
    """

    alert_id: str | Unset = UNSET
    score: ScoreRep | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alert_id = self.alert_id

        score: dict[str, Any] | Unset = UNSET
        if not isinstance(self.score, Unset):
            score = self.score.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if score is not UNSET:
            field_dict["score"] = score

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.score_rep import ScoreRep  # noqa: PLC0415

        d = dict(src_dict)
        alert_id = d.pop("alertId", UNSET)

        _score = d.pop("score", UNSET)
        if _score is None:
            _score = null_as_unset(cls.__name__, "score")
        score: ScoreRep | Unset
        if isinstance(_score, Unset):
            score = UNSET
        else:
            score = ScoreRep.from_dict(_score)

        alert_rescore_result = cls(
            alert_id=alert_id,
            score=score,
        )

        alert_rescore_result.additional_properties = d
        return alert_rescore_result

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
