"""Reusable workflow operations."""

from typing import Any, Dict, List, Mapping, cast

from ..models import WorkflowDefinition, WorkflowRun, WorkflowVersion
from ..path_segments import encode_path_segment
from .base import Resource


class WorkflowsResource(Resource):
    def list(self) -> List[WorkflowDefinition]:
        data = cast(Mapping[str, Any], self._transport.request_json("GET", "/workflows") or {})
        return [WorkflowDefinition.from_dict(item) for item in data.get("items", [])]

    def create(self, body: Mapping[str, Any]) -> Dict[str, Any]:
        return dict(cast(Mapping[str, Any], self._transport.request_json("POST", "/workflows", body=body) or {}))

    def get(self, workflow_id: str) -> WorkflowDefinition:
        data = self._transport.request_json("GET", f"/workflows/{encode_path_segment(workflow_id)}")
        return WorkflowDefinition.from_dict(cast(Mapping[str, Any], data or {}))

    def update(self, workflow_id: str, body: Mapping[str, Any]) -> WorkflowDefinition:
        data = self._transport.request_json("PATCH", f"/workflows/{encode_path_segment(workflow_id)}", body=body)
        return WorkflowDefinition.from_dict(cast(Mapping[str, Any], data or {}))

    def publish(self, workflow_id: str) -> WorkflowVersion:
        data = self._transport.request_json("POST", f"/workflows/{encode_path_segment(workflow_id)}/publish")
        return WorkflowVersion.from_dict(cast(Mapping[str, Any], data or {}))

    def run(self, workflow_id: str, body: Mapping[str, Any]) -> WorkflowRun:
        data = self._transport.request_json("POST", f"/workflows/{encode_path_segment(workflow_id)}/runs", body=body)
        return WorkflowRun.from_dict(cast(Mapping[str, Any], data or {}))
