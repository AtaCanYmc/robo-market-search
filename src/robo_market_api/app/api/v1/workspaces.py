"""Multi-user workspace management and API key authentication endpoints."""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from robo_market_api.app.services.metering import UsageMeter, UsageSummary
from robo_market_api.app.services.workspace_sync import (
    CreateDeliveryRequest,
    RestoreSummary,
    RestoreWorkspaceRequest,
    SyncedBomProject,
    SyncedDelivery,
    SyncedInventoryItem,
    UpsertBomProjectRequest,
    UpsertInventoryRequest,
    VersionConflictError,
    WorkspaceBackup,
    WorkspaceSyncStore,
)
from robo_market_api.app.services.workspaces import (
    ApiKeySummary,
    AuthenticatedPrincipal,
    CreatedApiKey,
    WorkspaceMember,
    WorkspaceRole,
    WorkspaceStore,
    WorkspaceSummary,
)


def private_response(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/workspaces", tags=["Workspaces"], dependencies=[Depends(private_response)])


def get_workspace_store(request: Request) -> WorkspaceStore:
    store = getattr(request.app.state, "workspaces", None)
    if not isinstance(store, WorkspaceStore):
        raise HTTPException(503, "Workspace storage is unavailable")
    return store


Store = Annotated[WorkspaceStore, Depends(get_workspace_store)]


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    owner_id: str = Field(min_length=1, max_length=120)


class AddMemberRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=120)
    role: WorkspaceRole = "member"


class CreateApiKeyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    role: WorkspaceRole = "member"
    rate_limit_per_minute: int = Field(default=60, ge=1, le=10_000, strict=True)
    monthly_quota: int = Field(default=10_000, ge=1, le=10_000_000, strict=True)


@router.post("", status_code=201, response_model=WorkspaceSummary)
def create_workspace(payload: CreateWorkspaceRequest, store: Store) -> WorkspaceSummary:
    return store.create_workspace(payload.name, payload.owner_id)


@router.get("", response_model=list[WorkspaceSummary])
def list_workspaces(store: Store, user_id: Optional[str] = None) -> list[WorkspaceSummary]:
    return store.list_workspaces(user_id=user_id)


@router.get("/me", response_model=AuthenticatedPrincipal)
def whoami(
    store: Store,
    workspace_key: Optional[str] = Header(default=None, alias="X-Workspace-Key"),
) -> AuthenticatedPrincipal:
    principal = store.authenticate_key(workspace_key or "")
    if principal is None:
        raise HTTPException(401, "Invalid or missing X-Workspace-Key")
    return principal


@router.post("/{workspace_id}/members", status_code=201, response_model=WorkspaceMember)
def add_member(workspace_id: str, payload: AddMemberRequest, store: Store) -> WorkspaceMember:
    member = store.add_member(workspace_id, payload.user_id, payload.role)
    if member is None:
        raise HTTPException(404, "Workspace not found")
    return member


@router.get("/{workspace_id}/members", response_model=list[WorkspaceMember])
def list_members(workspace_id: str, store: Store) -> list[WorkspaceMember]:
    members = store.list_members(workspace_id)
    if members is None:
        raise HTTPException(404, "Workspace not found")
    return members


@router.post("/{workspace_id}/keys", status_code=201, response_model=CreatedApiKey)
def create_api_key(workspace_id: str, payload: CreateApiKeyRequest, store: Store) -> CreatedApiKey:
    created = store.create_api_key(
        workspace_id,
        payload.name,
        role=payload.role,
        rate_limit_per_minute=payload.rate_limit_per_minute,
        monthly_quota=payload.monthly_quota,
    )
    if created is None:
        raise HTTPException(404, "Workspace not found")
    return created


@router.get("/{workspace_id}/keys", response_model=list[ApiKeySummary])
def list_api_keys(workspace_id: str, store: Store) -> list[ApiKeySummary]:
    keys = store.list_api_keys(workspace_id)
    if keys is None:
        raise HTTPException(404, "Workspace not found")
    return keys


@router.delete("/{workspace_id}/keys/{key_id}", status_code=204)
def revoke_api_key(workspace_id: str, key_id: str, store: Store) -> Response:
    if not store.revoke_api_key(workspace_id, key_id):
        raise HTTPException(404, "API key not found")
    return Response(status_code=204)


@router.get("/{workspace_id}/usage", response_model=UsageSummary)
def workspace_usage(workspace_id: str, request: Request, store: Store) -> UsageSummary:
    if store.get_workspace(workspace_id) is None:
        raise HTTPException(404, "Workspace not found")
    meter = getattr(request.app.state, "usage_meter", None)
    if not isinstance(meter, UsageMeter):
        raise HTTPException(503, "Usage metering storage is unavailable")
    return meter.summary(workspace_id)


def _sync_store(request: Request, store: Store, workspace_id: str) -> WorkspaceSyncStore:
    if store.get_workspace(workspace_id) is None:
        raise HTTPException(404, "Workspace not found")
    sync = getattr(request.app.state, "workspace_sync", None)
    if not isinstance(sync, WorkspaceSyncStore):
        raise HTTPException(503, "Workspace sync storage is unavailable")
    return sync


@router.get("/{workspace_id}/bom-projects", response_model=list[SyncedBomProject])
def list_bom_projects(workspace_id: str, request: Request, store: Store) -> list[SyncedBomProject]:
    return _sync_store(request, store, workspace_id).list_bom_projects(workspace_id)


@router.put("/{workspace_id}/bom-projects/{project_id}", response_model=SyncedBomProject)
def upsert_bom_project(
    workspace_id: str,
    project_id: str,
    payload: UpsertBomProjectRequest,
    request: Request,
    store: Store,
) -> SyncedBomProject:
    sync = _sync_store(request, store, workspace_id)
    try:
        return sync.upsert_bom_project(workspace_id, project_id, payload)
    except VersionConflictError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.delete("/{workspace_id}/bom-projects/{project_id}", status_code=204)
def delete_bom_project(workspace_id: str, project_id: str, request: Request, store: Store) -> Response:
    if not _sync_store(request, store, workspace_id).delete_bom_project(workspace_id, project_id):
        raise HTTPException(404, "BOM project not found")
    return Response(status_code=204)


@router.get("/{workspace_id}/inventory", response_model=list[SyncedInventoryItem])
def list_inventory(workspace_id: str, request: Request, store: Store) -> list[SyncedInventoryItem]:
    return _sync_store(request, store, workspace_id).list_inventory(workspace_id)


@router.put("/{workspace_id}/inventory/{part_key}", response_model=SyncedInventoryItem)
def upsert_inventory(
    workspace_id: str,
    part_key: str,
    payload: UpsertInventoryRequest,
    request: Request,
    store: Store,
) -> SyncedInventoryItem:
    return _sync_store(request, store, workspace_id).upsert_inventory(workspace_id, part_key, payload)


@router.get("/{workspace_id}/deliveries", response_model=list[SyncedDelivery])
def list_deliveries(workspace_id: str, request: Request, store: Store) -> list[SyncedDelivery]:
    return _sync_store(request, store, workspace_id).list_deliveries(workspace_id)


@router.post("/{workspace_id}/deliveries", status_code=201, response_model=SyncedDelivery)
def add_delivery(
    workspace_id: str,
    payload: CreateDeliveryRequest,
    request: Request,
    store: Store,
) -> SyncedDelivery:
    return _sync_store(request, store, workspace_id).add_delivery(workspace_id, payload)


@router.get("/{workspace_id}/backup", response_model=WorkspaceBackup)
def export_workspace_backup(workspace_id: str, request: Request, store: Store) -> WorkspaceBackup:
    return _sync_store(request, store, workspace_id).export_backup(workspace_id)


@router.post("/{workspace_id}/restore", response_model=RestoreSummary)
def restore_workspace_backup(
    workspace_id: str,
    payload: RestoreWorkspaceRequest,
    request: Request,
    store: Store,
) -> RestoreSummary:
    return _sync_store(request, store, workspace_id).restore_backup(workspace_id, payload)
