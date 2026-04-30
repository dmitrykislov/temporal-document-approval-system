from __future__ import annotations

import logging

from temporalio.api.enums.v1 import IndexedValueType
from temporalio.api.operatorservice.v1 import AddSearchAttributesRequest
from temporalio.client import Client
from temporalio.service import RPCError, RPCStatusCode

from src.doc_approval.config import (
    SEARCH_ATTR_DECISION,
    SEARCH_ATTR_SUBMITTER,
    SEARCH_ATTR_TITLE,
    TEMPORAL_NAMESPACE,
)

log = logging.getLogger(__name__)

_SEARCH_ATTRS = {
    SEARCH_ATTR_SUBMITTER: IndexedValueType.INDEXED_VALUE_TYPE_KEYWORD,
    SEARCH_ATTR_TITLE: IndexedValueType.INDEXED_VALUE_TYPE_TEXT,
    SEARCH_ATTR_DECISION: IndexedValueType.INDEXED_VALUE_TYPE_KEYWORD,
}


async def ensure_registered(client: Client) -> None:
    """Register custom search attributes; idempotent on ALREADY_EXISTS."""
    try:
        await client.operator_service.add_search_attributes(
            AddSearchAttributesRequest(
                namespace=TEMPORAL_NAMESPACE,
                search_attributes=_SEARCH_ATTRS,
            )
        )
        log.info("Registered search attributes: %s", list(_SEARCH_ATTRS.keys()))
    except RPCError as e:
        if e.status == RPCStatusCode.ALREADY_EXISTS:
            log.debug("Search attributes already registered")
            return
        raise
