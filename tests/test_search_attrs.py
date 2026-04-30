from unittest.mock import AsyncMock, MagicMock

import pytest
from temporalio.service import RPCError, RPCStatusCode

from src.doc_approval.search_attrs import ensure_registered


def _make_client_with_op_service():
    op_service = MagicMock()
    op_service.add_search_attributes = AsyncMock()
    client = MagicMock()
    client.operator_service = op_service
    return client, op_service


async def test_ensure_registered_calls_add():
    client, op = _make_client_with_op_service()
    await ensure_registered(client)
    op.add_search_attributes.assert_awaited_once()


async def test_ensure_registered_swallows_already_exists():
    client, op = _make_client_with_op_service()
    op.add_search_attributes.side_effect = RPCError(
        "already exists", RPCStatusCode.ALREADY_EXISTS, b""
    )
    # No exception raised.
    await ensure_registered(client)


async def test_ensure_registered_propagates_other_errors():
    client, op = _make_client_with_op_service()
    op.add_search_attributes.side_effect = RPCError(
        "boom", RPCStatusCode.INTERNAL, b""
    )
    with pytest.raises(RPCError):
        await ensure_registered(client)
