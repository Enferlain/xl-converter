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
