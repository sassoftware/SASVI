# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.data_store_connection_type import (
    DataStoreConnectionType,
    check_data_store_connection_type,
)
from ..models.data_store_type import DataStoreType, check_data_store_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.sas_properties import SasProperties


T = TypeVar("T", bound="DataStore")


@_attrs_define
class DataStore:
    """Information that is used for connecting to a database such as Oracle or SQL Server.

    Attributes:
        id (int | Unset): The primary key that uniquely identifies this metadata object.
        created_by (str | Unset): The user ID that created this metadata object.
        created_at (datetime.datetime | Unset): The timestamp that indicates when this metadata object was created.
        last_updated_by (str | Unset): The user ID that most recently modified this metadata object.
        last_updated_at (datetime.datetime | Unset): The timestamp that indicates when this metadata object was last
            modified.
        name (str | Unset): The name of the data store.
        type_ (DataStoreType | Unset): The type of the data store.
        default_schema_name (str | Unset): The default schema name to be used for the data store.
        version (int | Unset): The internal version number for this data store.
        connection_type (DataStoreConnectionType | Unset): The type of database the system.
        host (str | Unset): The host name for the database server.
        port (str | Unset): The TCP/IP port number for connecting to the database server.
        username (str | Unset): The user name for connecting to the database server.
        password (str | Unset): The password for connecting to the database server.
        database_name_or_service_name (str | Unset): The name of the database to which to connect.
        schema (str | Unset): The name of the target schema within the database.
        reindex_required (bool | Unset): Specifies whether all entity, relationship, and transaction types need to be
            reindexed after making an update to the data store.
        is_cas_distributed_data_load_supported (bool | Unset): Specifies whether the data store supports the CAS
            "Distributed Data Load" feature.
        initial_size (int | Unset): The initial starting size for the database connection pool.
        max_idle (int | Unset): The maximum number of idle connections that are allowed in the connection pool.
        min_idle (int | Unset): The minimum number of idle connections that are allowed in the connection pool.
        max_active (int | Unset): The maximum number of active connections that are allowed in the connection pool.
        handle (str | Unset): A string that is used to group key-value pairs that belong to a single data store
            (analogous to a folder). When creating a data store, this value must be unique. No other data store can have the
            same "handle" value. It is the responsibility of the client to determine a unique value.
        url_appended_parameters (str | Unset): Additional JDBC connection parameters that are appended to the end of the
            connection string.
        advanced_properties (SasProperties | Unset): Contains a set of properties, each of which is a pair that consists
            of a string name and a string value. This schema is based on http://{SAS API
            Portal}/reference/schema/application/vnd.sas.properties/v1/properties.json.
        assigned_time_zone (str | Unset): The default timezone for timestamp values that are stored in the database.
    """

    id: int | Unset = UNSET
    created_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    last_updated_by: str | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    name: str | Unset = UNSET
    type_: DataStoreType | Unset = UNSET
    default_schema_name: str | Unset = UNSET
    version: int | Unset = UNSET
    connection_type: DataStoreConnectionType | Unset = UNSET
    host: str | Unset = UNSET
    port: str | Unset = UNSET
    username: str | Unset = UNSET
    password: str | Unset = UNSET
    database_name_or_service_name: str | Unset = UNSET
    schema: str | Unset = UNSET
    reindex_required: bool | Unset = UNSET
    is_cas_distributed_data_load_supported: bool | Unset = UNSET
    initial_size: int | Unset = UNSET
    max_idle: int | Unset = UNSET
    min_idle: int | Unset = UNSET
    max_active: int | Unset = UNSET
    handle: str | Unset = UNSET
    url_appended_parameters: str | Unset = UNSET
    advanced_properties: SasProperties | Unset = UNSET
    assigned_time_zone: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        created_by = self.created_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        last_updated_by = self.last_updated_by

        last_updated_at: str | Unset = UNSET
        if not isinstance(self.last_updated_at, Unset):
            last_updated_at = self.last_updated_at.isoformat()

        name = self.name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        default_schema_name = self.default_schema_name

        version = self.version

        connection_type: str | Unset = UNSET
        if not isinstance(self.connection_type, Unset):
            connection_type = self.connection_type

        host = self.host

        port = self.port

        username = self.username

        password = self.password

        database_name_or_service_name = self.database_name_or_service_name

        schema = self.schema

        reindex_required = self.reindex_required

        is_cas_distributed_data_load_supported = self.is_cas_distributed_data_load_supported

        initial_size = self.initial_size

        max_idle = self.max_idle

        min_idle = self.min_idle

        max_active = self.max_active

        handle = self.handle

        url_appended_parameters = self.url_appended_parameters

        advanced_properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.advanced_properties, Unset):
            advanced_properties = self.advanced_properties.to_dict()

        assigned_time_zone = self.assigned_time_zone

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if last_updated_by is not UNSET:
            field_dict["lastUpdatedBy"] = last_updated_by
        if last_updated_at is not UNSET:
            field_dict["lastUpdatedAt"] = last_updated_at
        if name is not UNSET:
            field_dict["name"] = name
        if type_ is not UNSET:
            field_dict["type"] = type_
        if default_schema_name is not UNSET:
            field_dict["defaultSchemaName"] = default_schema_name
        if version is not UNSET:
            field_dict["version"] = version
        if connection_type is not UNSET:
            field_dict["connectionType"] = connection_type
        if host is not UNSET:
            field_dict["host"] = host
        if port is not UNSET:
            field_dict["port"] = port
        if username is not UNSET:
            field_dict["username"] = username
        if password is not UNSET:
            field_dict["password"] = password
        if database_name_or_service_name is not UNSET:
            field_dict["databaseNameOrServiceName"] = database_name_or_service_name
        if schema is not UNSET:
            field_dict["schema"] = schema
        if reindex_required is not UNSET:
            field_dict["reindexRequired"] = reindex_required
        if is_cas_distributed_data_load_supported is not UNSET:
            field_dict["isCasDistributedDataLoadSupported"] = is_cas_distributed_data_load_supported
        if initial_size is not UNSET:
            field_dict["initialSize"] = initial_size
        if max_idle is not UNSET:
            field_dict["maxIdle"] = max_idle
        if min_idle is not UNSET:
            field_dict["minIdle"] = min_idle
        if max_active is not UNSET:
            field_dict["maxActive"] = max_active
        if handle is not UNSET:
            field_dict["handle"] = handle
        if url_appended_parameters is not UNSET:
            field_dict["urlAppendedParameters"] = url_appended_parameters
        if advanced_properties is not UNSET:
            field_dict["advancedProperties"] = advanced_properties
        if assigned_time_zone is not UNSET:
            field_dict["assignedTimeZone"] = assigned_time_zone

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sas_properties import SasProperties  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        created_by = d.pop("createdBy", UNSET)

        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        last_updated_by = d.pop("lastUpdatedBy", UNSET)

        _last_updated_at = d.pop("lastUpdatedAt", UNSET)
        if _last_updated_at is None:
            _last_updated_at = null_as_unset(cls.__name__, "lastUpdatedAt")
        last_updated_at: datetime.datetime | Unset
        if isinstance(_last_updated_at, Unset):
            last_updated_at = UNSET
        else:
            last_updated_at = datetime.datetime.fromisoformat(_last_updated_at)

        name = d.pop("name", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: DataStoreType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_data_store_type(_type_)

        default_schema_name = d.pop("defaultSchemaName", UNSET)

        version = d.pop("version", UNSET)

        _connection_type = d.pop("connectionType", UNSET)
        if _connection_type is None:
            _connection_type = null_as_unset(cls.__name__, "connectionType")
        connection_type: DataStoreConnectionType | Unset
        if isinstance(_connection_type, Unset):
            connection_type = UNSET
        else:
            connection_type = check_data_store_connection_type(_connection_type)

        host = d.pop("host", UNSET)

        port = d.pop("port", UNSET)

        username = d.pop("username", UNSET)

        password = d.pop("password", UNSET)

        database_name_or_service_name = d.pop("databaseNameOrServiceName", UNSET)

        schema = d.pop("schema", UNSET)

        reindex_required = d.pop("reindexRequired", UNSET)

        is_cas_distributed_data_load_supported = d.pop("isCasDistributedDataLoadSupported", UNSET)

        initial_size = d.pop("initialSize", UNSET)

        max_idle = d.pop("maxIdle", UNSET)

        min_idle = d.pop("minIdle", UNSET)

        max_active = d.pop("maxActive", UNSET)

        handle = d.pop("handle", UNSET)

        url_appended_parameters = d.pop("urlAppendedParameters", UNSET)

        _advanced_properties = d.pop("advancedProperties", UNSET)
        if _advanced_properties is None:
            _advanced_properties = null_as_unset(cls.__name__, "advancedProperties")
        advanced_properties: SasProperties | Unset
        if isinstance(_advanced_properties, Unset):
            advanced_properties = UNSET
        else:
            advanced_properties = SasProperties.from_dict(_advanced_properties)

        assigned_time_zone = d.pop("assignedTimeZone", UNSET)

        data_store = cls(
            id=id,
            created_by=created_by,
            created_at=created_at,
            last_updated_by=last_updated_by,
            last_updated_at=last_updated_at,
            name=name,
            type_=type_,
            default_schema_name=default_schema_name,
            version=version,
            connection_type=connection_type,
            host=host,
            port=port,
            username=username,
            password=password,
            database_name_or_service_name=database_name_or_service_name,
            schema=schema,
            reindex_required=reindex_required,
            is_cas_distributed_data_load_supported=is_cas_distributed_data_load_supported,
            initial_size=initial_size,
            max_idle=max_idle,
            min_idle=min_idle,
            max_active=max_active,
            handle=handle,
            url_appended_parameters=url_appended_parameters,
            advanced_properties=advanced_properties,
            assigned_time_zone=assigned_time_zone,
        )

        data_store.additional_properties = d
        return data_store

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
