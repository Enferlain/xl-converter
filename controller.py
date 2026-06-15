from __future__ import annotations

import logging
import os
import textwrap
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any

from core.events import EventHook
from core.metadata import (
    isExifToolAvailable,
    resolveMetadataMode,
    shouldEmbedPngTextInJxlXlc,
    shouldEmbedPngTextInJxlXmp,
)
from core.pathing import UniquePathStore
from core.worker import Worker
from data.items import Items
from data.process_manager import ProcessManager
from data.thread_manager import ThreadManager
from data.time_left import TimeLeft
import data.task_status as task_status


class CheckFlags(Enum):
    DUMMY_FLAG = auto()


@dataclass
class CheckStatus:
    allowed_to_proceed: bool = True
    display_error: bool = False
    error_title: str = ""
    error_description: str = ""
    flags: list[CheckFlags] = field(default_factory=list)

    def setError(self, title: str, description: str, allowed_to_proceed: bool = False, display_error: bool = True) -> None:
        self.display_error = display_error
        self.error_title = title
        self.error_description = description
        self.allowed_to_proceed = allowed_to_proceed

    def addFlags(self, *new_flags: CheckFlags) -> None:
        for new_flag in new_flags:
            if new_flag not in self.flags:
                self.flags.append(new_flag)


class Controller:
    def __init__(self) -> None:
        self.processing_started = EventHook()
        self.processing_finished = EventHook()
        self.exception = EventHook()
        self.update_progress_line1 = EventHook()
        self.update_progress_line2 = EventHook()
        self.update_progress_value = EventHook()

        self.time_left = TimeLeft()
        self.thread_manager = ThreadManager()
        self.items = Items()
        self.mutex = threading.Lock()
        self.state_lock = threading.Lock()
        self.finish_emitted = False
        self._thread: threading.Thread | None = None
        self._executor: ThreadPoolExecutor | None = None

    def _iterSourceExtensions(self) -> list[str]:
        return [
            self.items.getItem(i)[0].suffix[1:].lower()
            for i in range(self.items.getItemCount())
        ]

    def checkProcessingRequirements(
        self,
        input_tab_item_count: int,
        sm_is_format_pool_empty: bool,
        output_tab_settings: dict[str, Any],
        modify_tab_settings: dict[str, Any],
        settings_tab_settings: dict[str, Any],
        active_job_count: int = 0,
    ) -> CheckStatus:
        output = CheckStatus()

        if input_tab_item_count == 0:
            output.setError(
                "Empty List",
                "File list is empty.\nPass at least one input image before starting a conversion.",
            )
            return output

        if output_tab_settings["custom_output_dir"]:
            custom_dir_path = Path(output_tab_settings["custom_output_dir_path"])
            if custom_dir_path.is_absolute():
                try:
                    os.makedirs(custom_dir_path, exist_ok=True)
                except OSError as err:
                    output.setError(
                        "Access Error",
                        f"Make sure the output path is accessible\nand you have write permissions to it.\n{textwrap.fill(str(err), width=75)}",
                    )
                    return output
            elif output_tab_settings["keep_dir_struct"]:
                output.setError(
                    "Path Conflict",
                    'A relative path cannot be combined with "Keep Folder Structure".\nEnter an absolute path instead.',
                )
                return output

        if output_tab_settings["format"] == "Smallest Lossless" and sm_is_format_pool_empty:
            output.setError("Format Error", "Select at least one format.")
            return output

        if self.items.getItemCount() == 0:
            output.setError("Data Error", "Something went wrong.\nParsed data is empty")
            return output

        if active_job_count > 0 or self.isProcessing():
            output.setError(
                "Still Processing",
                "Another conversion job is already running.\nWait for it to finish before starting a new one.",
            )
            return output

        source_extensions = self._iterSourceExtensions()
        output_ext = "jxl" if output_tab_settings.get("format") == "JPEG XL" else output_tab_settings.get("format", "").lower()
        png_text_embedding_enabled = settings_tab_settings.get("jxl_png_text_to_xmp", True)
        png_text_xlc_enabled = settings_tab_settings.get("jxl_png_text_to_xlc", True)
        resolved_metadata_modes = {
            resolveMetadataMode(src_ext, output_ext, modify_tab_settings["misc"]["keep_metadata"])
            for src_ext in source_extensions
        }
        requires_exiftool = any(mode.startswith("ExifTool") for mode in resolved_metadata_modes)
        embed_png_text_in_jxl = any(
            shouldEmbedPngTextInJxlXmp(
                src_ext,
                output_ext,
                modify_tab_settings["misc"]["keep_metadata"],
                enabled=png_text_embedding_enabled,
            )
            for src_ext in source_extensions
        )
        embed_png_text_in_jxl_xlc = any(
            shouldEmbedPngTextInJxlXlc(
                src_ext,
                output_ext,
                modify_tab_settings["misc"]["keep_metadata"],
                enabled=png_text_xlc_enabled,
            )
            for src_ext in source_extensions
        )
        has_jpegli_encoder_preserve_conflict = (
            output_tab_settings["format"] == "JPEG"
            and settings_tab_settings["jpg_encoder"] == "JPEGLI"
            and "Encoder - Preserve" in resolved_metadata_modes
        )

        if requires_exiftool or embed_png_text_in_jxl or embed_png_text_in_jxl_xlc:
            exiftool_available = isExifToolAvailable()
            if not exiftool_available[0]:
                output.setError("ExifTool Unavailable", exiftool_available[1])
                return output

            for cur_mode in sorted(mode for mode in resolved_metadata_modes if mode.startswith("ExifTool")):
                et_args = settings_tab_settings["exiftool_args"][cur_mode].strip().split(" ")
                if len(et_args) == 1 and et_args[0] == "":
                    msg = f'Argument list for "{cur_mode}" is empty.'
                    if cur_mode == "ExifTool - Custom":
                        msg += "\nChange metadata mode or add arguments in the backend settings payload."
                    else:
                        msg += "\nReset it to a non-empty default before starting the conversion."
                    output.setError("ExifTool Error", msg)
                    return output
        elif has_jpegli_encoder_preserve_conflict:
            output.setError(
                "Metadata Mode Unavailable",
                "The `Encoder - Preserve` metadata mode is unavailable for JPEGLI.\nPick `ExifTool - Preserve` to keep metadata.",
            )
            return output

        return output

    def parseData(self, order: str, input_tab_items: list[tuple[str | Path, str | Path]]) -> None:
        self.items.clear()
        normalized_items = [(Path(abs_path), Path(anchor_path)) for abs_path, anchor_path in input_tab_items]
        self.items.parseData(order, *normalized_items)

    def startProcessing(
        self,
        output_tab_settings: dict[str, Any],
        modify_tab_settings: dict[str, Any],
        settings_tab_settings: dict[str, Any],
        used_thread_count: int,
    ) -> None:
        if self.isProcessing():
            raise RuntimeError("Processing is already running.")

        self._thread = threading.Thread(
            target=self._run_processing,
            args=(output_tab_settings, modify_tab_settings, settings_tab_settings, used_thread_count),
            daemon=True,
        )
        self._thread.start()

    def wait(self, timeout: float | None = None) -> None:
        if self._thread is not None:
            self._thread.join(timeout=timeout)

    def isProcessing(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def finishProcessing(self) -> None:
        with self.state_lock:
            if self.finish_emitted:
                return
            self.finish_emitted = True

        self.time_left.stopCounting()
        self.processing_finished.emit()
        ProcessManager.clear()

    def getItemCount(self) -> int:
        return self.items.getItemCount()

    def getCompletedItemCount(self) -> int:
        return self.items.getCompletedItemCount()

    def cancel(self) -> None:
        task_status.cancel()
        ProcessManager.terminateAll()

    def workerStarted(self, n: int) -> None:
        logging.debug("[Worker #%s] Started", n)

    def workerCompleted(self, n: int, skipped: bool) -> None:
        with self.state_lock:
            self.items.addCompletedItem()
            if not skipped:
                time_left_text = self.time_left.addCompletedItem()
            else:
                time_left_text = self.time_left.addSkippedItem()
            completed = self.items.getCompletedItemCount()
            total = self.items.getItemCount()

        self.update_progress_line1.emit(f"Converted {completed} out of {total} images")
        self.update_progress_line2.emit(time_left_text)
        self.update_progress_value.emit(completed)

        if completed >= total or task_status.wasCanceled():
            self.finishProcessing()

        logging.debug("[Worker #%s] Completed", n)

    def workerCanceled(self, n: int) -> None:
        self.finishProcessing()
        logging.debug("[Worker #%s] Canceled", n)

    def _run_processing(
        self,
        output_tab_settings: dict[str, Any],
        modify_tab_settings: dict[str, Any],
        settings_tab_settings: dict[str, Any],
        used_thread_count: int,
    ) -> None:
        self.thread_manager.configure(
            self.items.getItemCount(),
            used_thread_count,
            settings_tab_settings["ram_optimizer"],
            settings_tab_settings["ram_optimizer_rules"],
            output_tab_settings["format"],
            settings_tab_settings["avif_encoder"],
            output_tab_settings["effort"],
            output_tab_settings["jxl_modular"],
            output_tab_settings["lossless"],
            output_tab_settings["intelligent_effort"],
        )
        task_status.reset()
        ProcessManager.clear()
        UniquePathStore.clear()
        self.finish_emitted = False

        params = output_tab_settings | modify_tab_settings
        worker_data = []
        for index in range(self.items.getItemCount()):
            abs_path, anchor_path = self.items.getItem(index)
            worker_data.append(
                Worker(
                    index,
                    abs_path,
                    anchor_path,
                    params,
                    settings_tab_settings,
                    self.thread_manager.getAvailableThreads(index),
                    self.mutex,
                    on_started=self.workerStarted,
                    on_completed=self.workerCompleted,
                    on_canceled=self.workerCanceled,
                    on_exception=lambda exc_id, msg, path: self.exception.emit(exc_id, msg, path),
                )
            )

        max_workers = self.thread_manager.getMaxConcurrentWorkers()
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

        self.time_left.startCounting(self.items.getItemCount())
        self.processing_started.emit()
        self.update_progress_line1.emit("Starting the conversion...")
        self.update_progress_line2.emit(self.time_left.getText())
        self.update_progress_value.emit(0)

        try:
            futures = [self._executor.submit(worker.run) for worker in worker_data]
            for future in futures:
                future.result()
        finally:
            if self._executor is not None:
                self._executor.shutdown(wait=True, cancel_futures=False)
                self._executor = None
            self.finishProcessing()
