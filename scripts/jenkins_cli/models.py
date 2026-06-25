"""
Jenkins Pydantic 模型
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TriggerJobResponse(BaseModel):
    job_name: str
    status: str
    queue_url: Optional[str] = None
    processed_params: Optional[Dict[str, str]] = None


class BuildStatusResponse(BaseModel):
    job_name: str
    build_number: int
    status: str = "UNKNOWN"
    timestamp: Optional[int] = None
    duration: Optional[int] = None
    url: Optional[str] = None


class ConsoleLogResponse(BaseModel):
    log: str
    has_more: bool = False
    log_size: Optional[int] = None


class JobParameter(BaseModel):
    name: str
    type: str
    default_value: Optional[Any] = None
    description: Optional[str] = None
    choices: Optional[List[str]] = None


class JobInfo(BaseModel):
    name: str
    description: Optional[str] = None
    parameters: List[JobParameter] = []
    last_build_number: Optional[int] = None
    last_build_status: Optional[str] = None


class JobInfoResponse(BaseModel):
    success: bool
    job_info: Optional[JobInfo] = None
    search_results: Optional[List[Dict[str, Any]]] = None
    message: str
    suggestions: Optional[List[str]] = None


class SummarizeBuildLogResponse(BaseModel):
    summary: str
    prompt_used: str
    sampling_config: Dict[str, Any]


class HealthCheckResponse(BaseModel):
    status: str
    details: Optional[str] = None


class JobTreeItem(BaseModel):
    name: str
    full_name: str
    type: str  # "job" or "folder"
    url: Optional[str] = None
    description: Optional[str] = None


class FolderInfo(BaseModel):
    name: str
    full_name: str
    description: Optional[str] = None
    jobs: List[JobTreeItem] = []
    folders: List[JobTreeItem] = []


class PipelineStage(BaseModel):
    id: str
    name: str
    status: str
    start_time: Optional[int] = None
    duration: Optional[int] = None
    logs: Optional[str] = None


class PipelineStageStatus(BaseModel):
    job_name: str
    build_number: int
    pipeline_status: str
    stages: List[PipelineStage] = []
    total_duration: Optional[int] = None
    estimated_duration: Optional[int] = None


class BuildArtifact(BaseModel):
    filename: str
    display_path: str
    relative_path: str
    size: Optional[int] = None
    timestamp: Optional[int] = None
    download_url: str


class ArtifactListResponse(BaseModel):
    job_name: str
    build_number: int
    artifacts: List[BuildArtifact] = []
    total_artifacts: int
    total_size: Optional[int] = None


class BatchJobOperation(BaseModel):
    job_name: str
    params: Optional[Dict[str, Any]] = None
    priority: int = 1


class BatchJobResult(BaseModel):
    job_name: str
    success: bool
    queue_url: Optional[str] = None
    build_number: Optional[int] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
    timestamp: Optional[int] = None


class BatchOperationResponse(BaseModel):
    operation_id: str
    total_jobs: int
    successful: int
    failed: int
    skipped: int
    results: List[BatchJobResult] = []
    total_execution_time: Optional[float] = None
    started_at: Optional[int] = None
    completed_at: Optional[int] = None


class BatchMonitoringResponse(BaseModel):
    operation_id: str
    jobs_status: List[Dict[str, Any]] = []
    overall_status: str
    progress_percentage: float
    estimated_completion: Optional[int] = None
