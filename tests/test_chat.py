from __future__ import annotations

import json

import httpx
import pytest
import respx

from textql import TextQL

BASE = "https://app.textql.com"
BRANCH = "e27d667e-43f7-4d32-9875-d96adac57b18"


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("branch", [BRANCH, None])
@respx.mock
def test_new_chat_transmits_ontology_branch(stream: bool, branch: str | None) -> None:
    path = "/v2/chats/stream" if stream else "/v2/chats"
    response = (
        httpx.Response(200, text='data: {"type":"done"}\n\n')
        if stream
        else httpx.Response(200, json={"chat_id": "new-chat"})
    )
    route = respx.post(BASE + path).mock(return_value=response)
    with TextQL(api_key="tql_test") as client:
        if stream:
            with client.chat.stream("hello", ontology_branch_id=branch) as events:
                assert list(events) == [{"type": "done"}]
        else:
            assert client.chat.create("hello", ontology_branch_id=branch)["chat_id"] == "new-chat"
    expected = {"question": "hello"}
    if branch is not None:
        expected["ontology_branch_id"] = branch
    assert json.loads(route.calls.last.request.content) == expected


@respx.mock
def test_file_upload_transmits_ontology_branch() -> None:
    route = respx.post(BASE + "/v2/chats").mock(
        return_value=httpx.Response(200, json={"chat_id": "new-chat"})
    )
    with TextQL(api_key="tql_test") as client:
        client.chat.create("hello", ontology_branch_id=BRANCH, files=[("note.txt", b"branch data")])
    request = route.calls.last.request
    assert request.headers["content-type"].startswith("multipart/form-data;")
    assert b'name="ontology_branch_id"\r\n\r\n' + BRANCH.encode() in request.content
    assert b'filename="note.txt"' in request.content
    assert b"branch data" in request.content
