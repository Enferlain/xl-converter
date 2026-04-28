from core.controller import CheckStatus
from core.events import EventHook
from backend.models import ConversionRequest
from backend.service import ConversionService


class DummyController:
    def __init__(self):
        self.processing_started = EventHook()
        self.processing_finished = EventHook()
        self.exception = EventHook()
        self.update_progress_line1 = EventHook()
        self.update_progress_line2 = EventHook()
        self.update_progress_value = EventHook()
        self._items = []

    def parseData(self, order, items):
        self._items = items

    def checkProcessingRequirements(self, *args, **kwargs):
        return CheckStatus()

    def startProcessing(self, *args, **kwargs):
        self.processing_started.emit()
        self.update_progress_line1.emit("Starting the conversion...")
        self.update_progress_line2.emit("Calculating time left...")
        self.update_progress_value.emit(len(self._items))
        self.processing_finished.emit()

    def cancel(self):
        return None

    def getItemCount(self):
        return len(self._items)


class DummyBlockingController(DummyController):
    def __init__(self):
        super().__init__()
        self.cancel_calls = 0

    def startProcessing(self, *args, **kwargs):
        self.processing_started.emit()
        self.update_progress_line1.emit("Starting the conversion...")
        self.update_progress_line2.emit("Calculating time left...")

    def cancel(self):
        self.cancel_calls += 1

    def finish(self):
        self.processing_finished.emit()


class DummyDeferredStartController(DummyController):
    def __init__(self):
        super().__init__()
        self.cancel_calls = 0

    def startProcessing(self, *args, **kwargs):
        return None

    def cancel(self):
        self.cancel_calls += 1

    def emit_started(self):
        self.processing_started.emit()

    def finish(self):
        self.processing_finished.emit()


def _request():
    return ConversionRequest(
        items=[{"path": "/tmp/example.png"}],
        output_settings={
            "format": "PNG",
            "smallest_format_pool": {"png": True, "webp": False, "jxl": False},
            "custom_output_dir": False,
            "custom_output_dir_path": "",
            "keep_dir_struct": False,
        },
        modify_settings={"misc": {"keep_metadata": "None", "keep_timestamps": False}},
        app_settings={
            "processing_order": "Original",
            "ram_optimizer": "Disabled",
            "ram_optimizer_rules": "",
            "avif_encoder": "AOM AV1",
            "jpg_encoder": "JPEGLI",
            "exiftool_args": {
                "ExifTool - Wipe": "",
                "ExifTool - Preserve": "",
                "ExifTool - Unsafe Wipe": "",
                "ExifTool - Custom": "",
            },
        },
        used_thread_count=1,
    )


def test_create_job_completes_with_dummy_controller(monkeypatch):
    monkeypatch.setattr("backend.service.Controller", DummyController)

    service = ConversionService()
    job = service.create_job(_request())

    assert job.status == "completed"
    assert job.progress_total == 1
    assert job.progress_current == 1


def test_get_job_returns_created_job(monkeypatch):
    monkeypatch.setattr("backend.service.Controller", DummyController)

    service = ConversionService()
    created = service.create_job(_request())
    fetched = service.get_job(created.job_id)

    assert fetched is not None
    assert fetched.job_id == created.job_id


def test_stream_job_emits_initial_snapshot(monkeypatch):
    monkeypatch.setattr("backend.service.Controller", DummyController)

    service = ConversionService()
    created = service.create_job(_request())
    messages = list(service.stream_job(created.job_id))

    assert len(messages) >= 1
    assert '"job_id":' in messages[0]
    assert '"status": "completed"' in messages[-1]


def test_cancel_job_keeps_active_slot_until_processing_finishes(monkeypatch):
    controllers = []

    def factory():
        controller = DummyBlockingController()
        controllers.append(controller)
        return controller

    monkeypatch.setattr("backend.service.Controller", factory)

    service = ConversionService()
    created = service.create_job(_request())
    canceled = service.cancel_job(created.job_id)
    rejected = service.create_job(_request())

    assert canceled is not None
    assert canceled.status == "canceled"
    assert canceled.finished_at is None
    assert rejected.status == "rejected"
    assert controllers[0].cancel_calls == 1

    controllers[0].finish()

    accepted = service.create_job(_request())
    assert accepted.status == "running"


def test_cancel_before_started_does_not_get_overwritten(monkeypatch):
    controllers = []

    def factory():
        controller = DummyDeferredStartController()
        controllers.append(controller)
        return controller

    monkeypatch.setattr("backend.service.Controller", factory)

    service = ConversionService()
    created = service.create_job(_request())
    canceled = service.cancel_job(created.job_id)

    assert created.status == "queued"
    assert canceled is not None
    assert canceled.status == "canceled"
    assert canceled.started_at is None

    controllers[0].emit_started()
    controllers[0].finish()

    finished = service.get_job(created.job_id)
    assert finished is not None
    assert finished.status == "canceled"
    assert finished.started_at is None
    assert finished.finished_at is not None
