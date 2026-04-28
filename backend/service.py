from __future__ import annotations

import json
import queue
import threading
from dataclasses import dataclass, field
from datetime import datetime, UTC
from pathlib import Path
from typing import Any
from uuid import uuid4

from core.controller import Controller
from core.update_checker import UpdateInfo, fetchUpdateInfo, isNewerVersionAvailable
from data.constants import VERSION

from .models import ConversionException, ConversionJobStatus, ConversionRequest, UpdateStatusResponse


TERMINAL_JOB_STATUSES = {"completed", "failed", "canceled", "rejected"}


def _utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass
class ConversionJob:
    job_id: str
    request: ConversionRequest
    status: str = "queued"
    created_at: datetime = field(default_factory=_utcnow)
    started_at: datetime | None = None
    finished_at: datetime | None = None
    progress_current: int = 0
    progress_total: int = 0
    progress_line1: str = ""
    progress_line2: str = ""
    exceptions: list[ConversionException] = field(default_factory=list)
    output: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    controller: Controller | None = None

    def to_model(self) -> ConversionJobStatus:
        return ConversionJobStatus(
            job_id=self.job_id,
            status=self.status,
            created_at=self.created_at,
            started_at=self.started_at,
            finished_at=self.finished_at,
            progress_current=self.progress_current,
            progress_total=self.progress_total,
            progress_line1=self.progress_line1,
            progress_line2=self.progress_line2,
            exceptions=self.exceptions,
            output=self.output,
            error=self.error,
        )


class ConversionService:
    def __init__(self) -> None:
        self._jobs: dict[str, ConversionJob] = {}
        self._lock = threading.Lock()
        self._active_job_id: str | None = None
        self._subscribers: dict[str, list[queue.Queue[str]]] = {}

    def list_jobs(self) -> list[ConversionJobStatus]:
        with self._lock:
            jobs = list(self._jobs.values())
        return [job.to_model() for job in jobs]

    def get_job(self, job_id: str) -> ConversionJobStatus | None:
        with self._lock:
            job = self._jobs.get(job_id)
        return None if job is None else job.to_model()

    def stream_job(self, job_id: str):
        subscriber: queue.Queue[str] = queue.Queue()

        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise KeyError(job_id)
            self._subscribers.setdefault(job_id, []).append(subscriber)
            initial_snapshot = self._serialize_job(job)

        subscriber.put(initial_snapshot)

        try:
            while True:
                message = subscriber.get()
                yield message
                if self._is_terminal_message(message):
                    break
        finally:
            with self._lock:
                subscribers = self._subscribers.get(job_id, [])
                try:
                    subscribers.remove(subscriber)
                except ValueError:
                    pass
                if not subscribers and job_id in self._subscribers:
                    del self._subscribers[job_id]

    def create_job(self, request: ConversionRequest) -> ConversionJobStatus:
        with self._lock:
            active_job_count = int(self._active_job_id is not None)
            if active_job_count:
                rejected_job = ConversionJob(job_id=str(uuid4()), request=request, status="rejected")
                rejected_job.error = "Another conversion job is already running."
                self._jobs[rejected_job.job_id] = rejected_job
                self._publish_locked(rejected_job.job_id)
                return rejected_job.to_model()

            job = ConversionJob(job_id=str(uuid4()), request=request)
            self._jobs[job.job_id] = job
            self._active_job_id = job.job_id

        controller = Controller()
        job.controller = controller
        input_items = self._normalize_items(request.items)
        controller.parseData(request.app_settings["processing_order"], input_items)

        sm_is_format_pool_empty = self._is_smallest_format_pool_empty(request.output_settings)
        check_status = controller.checkProcessingRequirements(
            len(request.items),
            sm_is_format_pool_empty,
            request.output_settings,
            request.modify_settings,
            request.app_settings,
            active_job_count=0,
        )

        if not check_status.allowed_to_proceed:
            with self._lock:
                job.status = "rejected"
                job.error = check_status.error_description or check_status.error_title
                job.finished_at = _utcnow()
                self._active_job_id = None
                self._publish_locked(job.job_id)
            return job.to_model()

        self._bind_controller(job, controller)
        controller.startProcessing(
            request.output_settings,
            request.modify_settings,
            request.app_settings,
            request.used_thread_count,
        )
        return job.to_model()

    def cancel_job(self, job_id: str) -> ConversionJobStatus | None:
        with self._lock:
            job = self._jobs.get(job_id)
        if job is None:
            return None

        if self._is_terminal_status(job.status):
            return job.to_model()

        if job.controller is not None:
            job.controller.cancel()

        with self._lock:
            job = self._jobs[job_id]
            if self._is_terminal_status(job.status):
                return job.to_model()
            job.status = "canceled"
            if not job.progress_line2:
                job.progress_line2 = "Cancellation requested..."
            self._publish_locked(job_id)
        return job.to_model()

    def get_update_status(self) -> UpdateStatusResponse:
        info: UpdateInfo = fetchUpdateInfo()
        return UpdateStatusResponse(
            current_version=VERSION,
            latest_version=info.latest_version,
            update_available=isNewerVersionAvailable(info.latest_version),
            download_url=info.download_url,
            message=info.message,
            message_url=info.message_url,
        )

    def _bind_controller(self, job: ConversionJob, controller: Controller) -> None:
        controller.processing_started.connect(lambda: self._mark_started(job.job_id, controller.getItemCount()))
        controller.processing_finished.connect(lambda: self._mark_finished(job.job_id))
        controller.update_progress_line1.connect(lambda text: self._update_progress_line1(job.job_id, text))
        controller.update_progress_line2.connect(lambda text: self._update_progress_line2(job.job_id, text))
        controller.update_progress_value.connect(lambda value: self._update_progress_value(job.job_id, value))
        controller.exception.connect(lambda code, message, path: self._append_exception(job.job_id, code, message, path))

    def _normalize_items(self, items) -> list[tuple[Path, Path]]:
        normalized = []
        for item in items:
            abs_path = Path(item.path)
            anchor_path = Path(item.anchor_path) if item.anchor_path else abs_path.parent
            normalized.append((abs_path, anchor_path))
        return normalized

    def _is_smallest_format_pool_empty(self, output_settings: dict[str, Any]) -> bool:
        pool = output_settings.get("smallest_format_pool", {})
        return not any(bool(value) for value in pool.values())

    def _mark_started(self, job_id: str, total: int) -> None:
        with self._lock:
            job = self._jobs[job_id]
            if job.status == "canceled":
                job.progress_total = total
                self._publish_locked(job_id)
                return
            if self._is_terminal_status(job.status):
                return
            job.status = "running"
            job.started_at = _utcnow()
            job.progress_total = total
            self._publish_locked(job_id)

    def _mark_finished(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            if job.status != "canceled":
                job.status = "completed" if not job.exceptions else "failed"
            job.finished_at = _utcnow()
            job.output = {"completed": job.progress_current, "total": job.progress_total}
            if self._active_job_id == job_id:
                self._active_job_id = None
            self._publish_locked(job_id)

    @staticmethod
    def _is_terminal_status(status: str) -> bool:
        return status in TERMINAL_JOB_STATUSES

    def _update_progress_line1(self, job_id: str, text: str) -> None:
        with self._lock:
            self._jobs[job_id].progress_line1 = text
            self._publish_locked(job_id)

    def _update_progress_line2(self, job_id: str, text: str) -> None:
        with self._lock:
            self._jobs[job_id].progress_line2 = text
            self._publish_locked(job_id)

    def _update_progress_value(self, job_id: str, value: int) -> None:
        with self._lock:
            self._jobs[job_id].progress_current = value
            self._publish_locked(job_id)

    def _append_exception(self, job_id: str, code: str, message: str, path: str) -> None:
        with self._lock:
            self._jobs[job_id].exceptions.append(
                ConversionException(code=code, message=message, path=path)
            )
            self._publish_locked(job_id)

    def _serialize_job(self, job: ConversionJob) -> str:
        model = job.to_model()
        payload = model.model_dump(mode="json")
        return f"event: job\ndata: {json.dumps(payload)}\n\n"

    def _publish_locked(self, job_id: str) -> None:
        job = self._jobs[job_id]
        message = self._serialize_job(job)
        for subscriber in self._subscribers.get(job_id, []):
            subscriber.put(message)

    def _is_terminal_message(self, message: str) -> bool:
        try:
            for line in message.splitlines():
                if line.startswith("data: "):
                    payload = json.loads(line[6:])
                    return payload.get("status") in {"completed", "failed", "canceled", "rejected"}
        except json.JSONDecodeError:
            return False
        return False
