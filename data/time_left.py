import logging
import time


class TimeLeft:
    def __init__(self) -> None:
        self.est_time_left_s: float | None = None
        self.start_time: float | None = None
        self.item_count = 0
        self.completed_item_count = 0

    def startCounting(self, item_count: int) -> str:
        self.start_time = time.time()
        self.item_count = item_count
        self.completed_item_count = 0
        self._updateEstimation()
        return self.getText()

    def stopCounting(self) -> None:
        self.est_time_left_s = None
        self.start_time = None
        self.item_count = 0
        self.completed_item_count = 0

    def addCompletedItem(self) -> str:
        if self.start_time is None:
            return self.getText()

        self.completed_item_count += 1
        self._updateEstimation()
        return self.getText()

    def addSkippedItem(self) -> str:
        if self.start_time is None:
            return self.getText()

        if self.item_count > 1:
            self.item_count -= 1
        self._updateEstimation()
        return self.getText()

    def getText(self) -> str:
        if self.start_time is None:
            return "Calculating time left..."

        self._updateEstimation()
        if self.est_time_left_s is None:
            return "Calculating time left..."
        return self._formatOutput(max(self.est_time_left_s, 0))

    def _updateEstimation(self) -> None:
        if self.item_count <= 0 or self.start_time is None:
            logging.error("[TimeLeft] Setup error")
            self.est_time_left_s = None
            return

        if self.completed_item_count < 1:
            self.est_time_left_s = None
            return

        try:
            alpha = 0.1
            current_time = time.time()
            elapsed_time = current_time - self.start_time
            items_left = self.item_count - self.completed_item_count

            if self.est_time_left_s is None:
                self.est_time_left_s = (elapsed_time / self.completed_item_count) * items_left
            elif items_left <= 0:
                self.est_time_left_s = 0
            else:
                new_est_time_per_item = elapsed_time / self.completed_item_count
                self.est_time_left_s = (new_est_time_per_item * items_left) * alpha + self.est_time_left_s * (1 - alpha)
        except Exception as err:
            logging.error("[TimeLeft] %s", err)
            self.est_time_left_s = None

    def _formatOutput(self, remaining_s: float) -> str:
        if remaining_s <= 1:
            return "Almost done..."

        d = int(remaining_s / (3600 * 24))
        h = int((remaining_s // 3600) % 24)
        m = int((remaining_s // 60) % 60)
        s = int(remaining_s % 60)

        output = ""
        if d:
            output += f"{d} d "
        if h:
            output += f"{h} h "
        if m:
            output += f"{m} m "
        if s:
            output += f"{s} s "

        output += "left"
        return output
