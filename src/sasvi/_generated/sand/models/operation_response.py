# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.operation_request_operation import (
    OperationRequestOperation,
    check_operation_request_operation,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.operation_request_parameters_for_make_index_searchable import (
        OperationRequestParametersForMakeIndexSearchable,
    )
    from ..models.operation_request_parameters_for_refresh_configuration import (
        OperationRequestParametersForRefreshConfiguration,
    )
    from ..models.type_status import TypeStatus


T = TypeVar("T", bound="OperationResponse")


@_attrs_define
class OperationResponse:
    """The response from a request to /admin/operations to perform an administration-related operation.

    Attributes:
        version (int | Unset): The representation version (1).
        operation (OperationRequestOperation | Unset): The name of the operation to be performed.
        parameters (OperationRequestParametersForMakeIndexSearchable | OperationRequestParametersForRefreshConfiguration
            | Unset): Any parameters relevant to the operation. See operation parameter definitions for more details.
        results (TypeStatus | Unset): Part of the response from /admin/operations where the operation is
            refreshConfiguration (for checking the consistency between the cached and stored configuration)
    """

    version: int | Unset = UNSET
    operation: OperationRequestOperation | Unset = UNSET
    parameters: (
        OperationRequestParametersForMakeIndexSearchable
        | OperationRequestParametersForRefreshConfiguration
        | Unset
    ) = UNSET
    results: TypeStatus | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.operation_request_parameters_for_refresh_configuration import (
            OperationRequestParametersForRefreshConfiguration,  # noqa: PLC0415
        )

        version = self.version

        operation: str | Unset = UNSET
        if not isinstance(self.operation, Unset):
            operation = self.operation

        parameters: dict[str, Any] | Unset
        if isinstance(self.parameters, Unset):
            parameters = UNSET
        elif isinstance(self.parameters, OperationRequestParametersForRefreshConfiguration):
            parameters = self.parameters.to_dict()
        else:
            parameters = self.parameters.to_dict()

        results: dict[str, Any] | Unset = UNSET
        if not isinstance(self.results, Unset):
            results = self.results.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if operation is not UNSET:
            field_dict["operation"] = operation
        if parameters is not UNSET:
            field_dict["parameters"] = parameters
        if results is not UNSET:
            field_dict["results"] = results

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.operation_request_parameters_for_make_index_searchable import (
            OperationRequestParametersForMakeIndexSearchable,  # noqa: PLC0415
        )
        from ..models.operation_request_parameters_for_refresh_configuration import (
            OperationRequestParametersForRefreshConfiguration,  # noqa: PLC0415
        )
        from ..models.type_status import TypeStatus  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        _operation = d.pop("operation", UNSET)
        if _operation is None:
            _operation = null_as_unset(cls.__name__, "operation")
        operation: OperationRequestOperation | Unset
        if isinstance(_operation, Unset):
            operation = UNSET
        else:
            operation = check_operation_request_operation(_operation)

        def _parse_parameters(
            data: object,
        ) -> (
            OperationRequestParametersForMakeIndexSearchable
            | OperationRequestParametersForRefreshConfiguration
            | Unset
        ):
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                parameters_type_0 = OperationRequestParametersForRefreshConfiguration.from_dict(
                    data
                )

                return parameters_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            parameters_type_1 = OperationRequestParametersForMakeIndexSearchable.from_dict(data)

            return parameters_type_1

        parameters = _parse_parameters(d.pop("parameters", UNSET))

        _results = d.pop("results", UNSET)
        if _results is None:
            _results = null_as_unset(cls.__name__, "results")
        results: TypeStatus | Unset
        if isinstance(_results, Unset):
            results = UNSET
        else:
            results = TypeStatus.from_dict(_results)

        operation_response = cls(
            version=version,
            operation=operation,
            parameters=parameters,
            results=results,
        )

        operation_response.additional_properties = d
        return operation_response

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
