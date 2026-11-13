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
    from ..models.dispositionqueue_rep import DispositionqueueRep
    from ..models.link import Link


T = TypeVar("T", bound="QueueRep")


@_attrs_define
class QueueRep:
    """A queue representation.

    Attributes:
        domain_id (str | Unset):
        queue_id (str | Unset):
        queue_name (str | Unset):
        queue_description (str | Unset):
        user_created_queue (bool | Unset):
        queue_priority (int | Unset):
        queue_status (str | Unset):
        service_sort_field (str | Unset):
        service_sort_order (str | Unset):
        suppress_default_duration (int | Unset):
        hold_default_duration (int | Unset):
        queue_auto_close_days (int | Unset):
        queue_auto_activate_score (int | Unset):
        queue_auto_activate_delta (int | Unset):
        default_process_id (str | Unset):
        queue_sticky (bool | Unset):
        accept_manual_alerts (bool | Unset):
        strategy_id (str | Unset):
        dispositions (list[DispositionqueueRep] | Unset):
        routing_rule (str | Unset):
        auto_disposition_id (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    domain_id: str | Unset = UNSET
    queue_id: str | Unset = UNSET
    queue_name: str | Unset = UNSET
    queue_description: str | Unset = UNSET
    user_created_queue: bool | Unset = UNSET
    queue_priority: int | Unset = UNSET
    queue_status: str | Unset = UNSET
    service_sort_field: str | Unset = UNSET
    service_sort_order: str | Unset = UNSET
    suppress_default_duration: int | Unset = UNSET
    hold_default_duration: int | Unset = UNSET
    queue_auto_close_days: int | Unset = UNSET
    queue_auto_activate_score: int | Unset = UNSET
    queue_auto_activate_delta: int | Unset = UNSET
    default_process_id: str | Unset = UNSET
    queue_sticky: bool | Unset = UNSET
    accept_manual_alerts: bool | Unset = UNSET
    strategy_id: str | Unset = UNSET
    dispositions: list[DispositionqueueRep] | Unset = UNSET
    routing_rule: str | Unset = UNSET
    auto_disposition_id: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = self.domain_id

        queue_id = self.queue_id

        queue_name = self.queue_name

        queue_description = self.queue_description

        user_created_queue = self.user_created_queue

        queue_priority = self.queue_priority

        queue_status = self.queue_status

        service_sort_field = self.service_sort_field

        service_sort_order = self.service_sort_order

        suppress_default_duration = self.suppress_default_duration

        hold_default_duration = self.hold_default_duration

        queue_auto_close_days = self.queue_auto_close_days

        queue_auto_activate_score = self.queue_auto_activate_score

        queue_auto_activate_delta = self.queue_auto_activate_delta

        default_process_id = self.default_process_id

        queue_sticky = self.queue_sticky

        accept_manual_alerts = self.accept_manual_alerts

        strategy_id = self.strategy_id

        dispositions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.dispositions, Unset):
            dispositions = []
            for dispositions_item_data in self.dispositions:
                dispositions_item = dispositions_item_data.to_dict()
                dispositions.append(dispositions_item)

        routing_rule = self.routing_rule

        auto_disposition_id = self.auto_disposition_id

        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        created_by = self.created_by

        modified_by = self.modified_by

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if domain_id is not UNSET:
            field_dict["domainId"] = domain_id
        if queue_id is not UNSET:
            field_dict["queueId"] = queue_id
        if queue_name is not UNSET:
            field_dict["queueName"] = queue_name
        if queue_description is not UNSET:
            field_dict["queueDescription"] = queue_description
        if user_created_queue is not UNSET:
            field_dict["userCreatedQueue"] = user_created_queue
        if queue_priority is not UNSET:
            field_dict["queuePriority"] = queue_priority
        if queue_status is not UNSET:
            field_dict["queueStatus"] = queue_status
        if service_sort_field is not UNSET:
            field_dict["serviceSortField"] = service_sort_field
        if service_sort_order is not UNSET:
            field_dict["serviceSortOrder"] = service_sort_order
        if suppress_default_duration is not UNSET:
            field_dict["suppressDefaultDuration"] = suppress_default_duration
        if hold_default_duration is not UNSET:
            field_dict["holdDefaultDuration"] = hold_default_duration
        if queue_auto_close_days is not UNSET:
            field_dict["queueAutoCloseDays"] = queue_auto_close_days
        if queue_auto_activate_score is not UNSET:
            field_dict["queueAutoActivateScore"] = queue_auto_activate_score
        if queue_auto_activate_delta is not UNSET:
            field_dict["queueAutoActivateDelta"] = queue_auto_activate_delta
        if default_process_id is not UNSET:
            field_dict["defaultProcessId"] = default_process_id
        if queue_sticky is not UNSET:
            field_dict["queueSticky"] = queue_sticky
        if accept_manual_alerts is not UNSET:
            field_dict["acceptManualAlerts"] = accept_manual_alerts
        if strategy_id is not UNSET:
            field_dict["strategyId"] = strategy_id
        if dispositions is not UNSET:
            field_dict["dispositions"] = dispositions
        if routing_rule is not UNSET:
            field_dict["routingRule"] = routing_rule
        if auto_disposition_id is not UNSET:
            field_dict["autoDispositionId"] = auto_disposition_id
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dispositionqueue_rep import DispositionqueueRep  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = d.pop("domainId", UNSET)

        queue_id = d.pop("queueId", UNSET)

        queue_name = d.pop("queueName", UNSET)

        queue_description = d.pop("queueDescription", UNSET)

        user_created_queue = d.pop("userCreatedQueue", UNSET)

        queue_priority = d.pop("queuePriority", UNSET)

        queue_status = d.pop("queueStatus", UNSET)

        service_sort_field = d.pop("serviceSortField", UNSET)

        service_sort_order = d.pop("serviceSortOrder", UNSET)

        suppress_default_duration = d.pop("suppressDefaultDuration", UNSET)

        hold_default_duration = d.pop("holdDefaultDuration", UNSET)

        queue_auto_close_days = d.pop("queueAutoCloseDays", UNSET)

        queue_auto_activate_score = d.pop("queueAutoActivateScore", UNSET)

        queue_auto_activate_delta = d.pop("queueAutoActivateDelta", UNSET)

        default_process_id = d.pop("defaultProcessId", UNSET)

        queue_sticky = d.pop("queueSticky", UNSET)

        accept_manual_alerts = d.pop("acceptManualAlerts", UNSET)

        strategy_id = d.pop("strategyId", UNSET)

        _dispositions = d.pop("dispositions", UNSET)
        if _dispositions is None:
            _dispositions = null_as_unset(cls.__name__, "dispositions")
        dispositions: list[DispositionqueueRep] | Unset = UNSET
        if _dispositions is not UNSET:
            dispositions = []
            for dispositions_item_data in _dispositions:
                dispositions_item = DispositionqueueRep.from_dict(dispositions_item_data)

                dispositions.append(dispositions_item)

        routing_rule = d.pop("routingRule", UNSET)

        auto_disposition_id = d.pop("autoDispositionId", UNSET)

        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        created_by = d.pop("createdBy", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        queue_rep = cls(
            domain_id=domain_id,
            queue_id=queue_id,
            queue_name=queue_name,
            queue_description=queue_description,
            user_created_queue=user_created_queue,
            queue_priority=queue_priority,
            queue_status=queue_status,
            service_sort_field=service_sort_field,
            service_sort_order=service_sort_order,
            suppress_default_duration=suppress_default_duration,
            hold_default_duration=hold_default_duration,
            queue_auto_close_days=queue_auto_close_days,
            queue_auto_activate_score=queue_auto_activate_score,
            queue_auto_activate_delta=queue_auto_activate_delta,
            default_process_id=default_process_id,
            queue_sticky=queue_sticky,
            accept_manual_alerts=accept_manual_alerts,
            strategy_id=strategy_id,
            dispositions=dispositions,
            routing_rule=routing_rule,
            auto_disposition_id=auto_disposition_id,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        queue_rep.additional_properties = d
        return queue_rep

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
