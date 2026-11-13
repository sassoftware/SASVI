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
    from ..models.generic_reference_rep import GenericReferenceRep
    from ..models.generic_version_reference_rep import GenericVersionReferenceRep
    from ..models.link import Link


T = TypeVar("T", bound="HistoricalMetricsSummaryRep")


@_attrs_define
class HistoricalMetricsSummaryRep:
    """A collection of work metrics details per workflow, user, or group.

    Attributes:
        mean_time_per_task_claim_time_basis (float | Unset): The average time spent per task using the claim time basis
            {NEW PROPERTY}.
        workflow_tasks (list[GenericReferenceRep] | Unset): A list of all tasks for this workflow version (only used
            when rolling up data to the workflow version level).
        time_on_completed_tasks_claim_time_basis (float | Unset): The total time spent on completed tasks using the
            claim time basis {NEW PROPERTY}.
        time_on_completed_tasks (float | Unset): The total time spent on completed tasks.
        median_time_per_task_claim_time_basis (float | Unset): The median time spent per task using the claim time basis
            {NEW PROPERTY}.
        mean_time_per_task (float | Unset): The average time spent per task.
        workflow_names (list[GenericReferenceRep] | Unset): A list of all workflow names related to this entity {NEW
            PROPERTY}.
        workflow_versions (list[GenericVersionReferenceRep] | Unset): A list of all versions of a workflow (only used
            when rolling up data to the workflow level).
        name (str | Unset): The name of the resource collected.
        time_on_uncompleted_tasks_claim_time_basis (float | Unset): The total time spent on uncompleted tasks using the
            claim time basis {NEW PROPERTY}.
        time_on_uncompleted_tasks (float | Unset): The total time on uncompleted tasks.
        links (list[Link] | Unset): The links that apply to this resource.
        id (str | Unset): The ID of the resource collected.
        label (str | Unset): The label of the resource collected.
        version (int | Unset): This media type's schema version number. This representation is version 1.
        median_time_per_task (float | Unset): The median time spent per task.
    """

    mean_time_per_task_claim_time_basis: float | Unset = UNSET
    workflow_tasks: list[GenericReferenceRep] | Unset = UNSET
    time_on_completed_tasks_claim_time_basis: float | Unset = UNSET
    time_on_completed_tasks: float | Unset = UNSET
    median_time_per_task_claim_time_basis: float | Unset = UNSET
    mean_time_per_task: float | Unset = UNSET
    workflow_names: list[GenericReferenceRep] | Unset = UNSET
    workflow_versions: list[GenericVersionReferenceRep] | Unset = UNSET
    name: str | Unset = UNSET
    time_on_uncompleted_tasks_claim_time_basis: float | Unset = UNSET
    time_on_uncompleted_tasks: float | Unset = UNSET
    links: list[Link] | Unset = UNSET
    id: str | Unset = UNSET
    label: str | Unset = UNSET
    version: int | Unset = UNSET
    median_time_per_task: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mean_time_per_task_claim_time_basis = self.mean_time_per_task_claim_time_basis

        workflow_tasks: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.workflow_tasks, Unset):
            workflow_tasks = []
            for workflow_tasks_item_data in self.workflow_tasks:
                workflow_tasks_item = workflow_tasks_item_data.to_dict()
                workflow_tasks.append(workflow_tasks_item)

        time_on_completed_tasks_claim_time_basis = self.time_on_completed_tasks_claim_time_basis

        time_on_completed_tasks = self.time_on_completed_tasks

        median_time_per_task_claim_time_basis = self.median_time_per_task_claim_time_basis

        mean_time_per_task = self.mean_time_per_task

        workflow_names: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.workflow_names, Unset):
            workflow_names = []
            for workflow_names_item_data in self.workflow_names:
                workflow_names_item = workflow_names_item_data.to_dict()
                workflow_names.append(workflow_names_item)

        workflow_versions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.workflow_versions, Unset):
            workflow_versions = []
            for workflow_versions_item_data in self.workflow_versions:
                workflow_versions_item = workflow_versions_item_data.to_dict()
                workflow_versions.append(workflow_versions_item)

        name = self.name

        time_on_uncompleted_tasks_claim_time_basis = self.time_on_uncompleted_tasks_claim_time_basis

        time_on_uncompleted_tasks = self.time_on_uncompleted_tasks

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        id = self.id

        label = self.label

        version = self.version

        median_time_per_task = self.median_time_per_task

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if mean_time_per_task_claim_time_basis is not UNSET:
            field_dict["meanTimePerTaskClaimTimeBasis"] = mean_time_per_task_claim_time_basis
        if workflow_tasks is not UNSET:
            field_dict["workflowTasks"] = workflow_tasks
        if time_on_completed_tasks_claim_time_basis is not UNSET:
            field_dict["timeOnCompletedTasksClaimTimeBasis"] = (
                time_on_completed_tasks_claim_time_basis
            )
        if time_on_completed_tasks is not UNSET:
            field_dict["timeOnCompletedTasks"] = time_on_completed_tasks
        if median_time_per_task_claim_time_basis is not UNSET:
            field_dict["medianTimePerTaskClaimTimeBasis"] = median_time_per_task_claim_time_basis
        if mean_time_per_task is not UNSET:
            field_dict["meanTimePerTask"] = mean_time_per_task
        if workflow_names is not UNSET:
            field_dict["workflowNames"] = workflow_names
        if workflow_versions is not UNSET:
            field_dict["workflowVersions"] = workflow_versions
        if name is not UNSET:
            field_dict["name"] = name
        if time_on_uncompleted_tasks_claim_time_basis is not UNSET:
            field_dict["timeOnUncompletedTasksClaimTimeBasis"] = (
                time_on_uncompleted_tasks_claim_time_basis
            )
        if time_on_uncompleted_tasks is not UNSET:
            field_dict["timeOnUncompletedTasks"] = time_on_uncompleted_tasks
        if links is not UNSET:
            field_dict["links"] = links
        if id is not UNSET:
            field_dict["id"] = id
        if label is not UNSET:
            field_dict["label"] = label
        if version is not UNSET:
            field_dict["version"] = version
        if median_time_per_task is not UNSET:
            field_dict["medianTimePerTask"] = median_time_per_task

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.generic_reference_rep import GenericReferenceRep  # noqa: PLC0415
        from ..models.generic_version_reference_rep import (
            GenericVersionReferenceRep,  # noqa: PLC0415
        )
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        mean_time_per_task_claim_time_basis = d.pop("meanTimePerTaskClaimTimeBasis", UNSET)

        _workflow_tasks = d.pop("workflowTasks", UNSET)
        if _workflow_tasks is None:
            _workflow_tasks = null_as_unset(cls.__name__, "workflowTasks")
        workflow_tasks: list[GenericReferenceRep] | Unset = UNSET
        if _workflow_tasks is not UNSET:
            workflow_tasks = []
            for workflow_tasks_item_data in _workflow_tasks:
                workflow_tasks_item = GenericReferenceRep.from_dict(workflow_tasks_item_data)

                workflow_tasks.append(workflow_tasks_item)

        time_on_completed_tasks_claim_time_basis = d.pop(
            "timeOnCompletedTasksClaimTimeBasis", UNSET
        )

        time_on_completed_tasks = d.pop("timeOnCompletedTasks", UNSET)

        median_time_per_task_claim_time_basis = d.pop("medianTimePerTaskClaimTimeBasis", UNSET)

        mean_time_per_task = d.pop("meanTimePerTask", UNSET)

        _workflow_names = d.pop("workflowNames", UNSET)
        if _workflow_names is None:
            _workflow_names = null_as_unset(cls.__name__, "workflowNames")
        workflow_names: list[GenericReferenceRep] | Unset = UNSET
        if _workflow_names is not UNSET:
            workflow_names = []
            for workflow_names_item_data in _workflow_names:
                workflow_names_item = GenericReferenceRep.from_dict(workflow_names_item_data)

                workflow_names.append(workflow_names_item)

        _workflow_versions = d.pop("workflowVersions", UNSET)
        if _workflow_versions is None:
            _workflow_versions = null_as_unset(cls.__name__, "workflowVersions")
        workflow_versions: list[GenericVersionReferenceRep] | Unset = UNSET
        if _workflow_versions is not UNSET:
            workflow_versions = []
            for workflow_versions_item_data in _workflow_versions:
                workflow_versions_item = GenericVersionReferenceRep.from_dict(
                    workflow_versions_item_data
                )

                workflow_versions.append(workflow_versions_item)

        name = d.pop("name", UNSET)

        time_on_uncompleted_tasks_claim_time_basis = d.pop(
            "timeOnUncompletedTasksClaimTimeBasis", UNSET
        )

        time_on_uncompleted_tasks = d.pop("timeOnUncompletedTasks", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        id = d.pop("id", UNSET)

        label = d.pop("label", UNSET)

        version = d.pop("version", UNSET)

        median_time_per_task = d.pop("medianTimePerTask", UNSET)

        historical_metrics_summary_rep = cls(
            mean_time_per_task_claim_time_basis=mean_time_per_task_claim_time_basis,
            workflow_tasks=workflow_tasks,
            time_on_completed_tasks_claim_time_basis=time_on_completed_tasks_claim_time_basis,
            time_on_completed_tasks=time_on_completed_tasks,
            median_time_per_task_claim_time_basis=median_time_per_task_claim_time_basis,
            mean_time_per_task=mean_time_per_task,
            workflow_names=workflow_names,
            workflow_versions=workflow_versions,
            name=name,
            time_on_uncompleted_tasks_claim_time_basis=time_on_uncompleted_tasks_claim_time_basis,
            time_on_uncompleted_tasks=time_on_uncompleted_tasks,
            links=links,
            id=id,
            label=label,
            version=version,
            median_time_per_task=median_time_per_task,
        )

        historical_metrics_summary_rep.additional_properties = d
        return historical_metrics_summary_rep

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
