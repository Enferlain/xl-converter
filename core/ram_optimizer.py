import logging
from dataclasses import dataclass
from typing import Literal, Optional
import os
import re

import core.convert as convert


@dataclass
class OptimizationRule:
    scope: Literal["all", "JPEG XL", "SVT-AV1-PSY"]
    threshold: float
    target: str


class RAMOptimizer:
    """Singleton for optimizing RAM. Not thread safe."""

    _instance: Optional["RAMOptimizer"] = None
    enabled: bool = False
    used_thread_count: Optional[int] = None
    rules: list[OptimizationRule] = []

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def setEnabled(cls, enabled: bool) -> None:
        cls.enabled = enabled

    @classmethod
    def isEnabled(cls) -> bool:
        return cls.enabled

    @classmethod
    def setUsedThreadCount(cls, used_thread_count: int) -> None:
        if used_thread_count < 1:
            logging.error("[RAM Optimizer - setUsedThreadCount] Expected used_thread_count >= 1.")
            return
        cls.used_thread_count = used_thread_count

    @classmethod
    def setOptimizationRules(cls, rules: list[OptimizationRule]) -> None:
        cls.rules = rules

    @staticmethod
    def parseOptimizationRules(rules_str: str) -> list[OptimizationRule]:
        valid_scopes = {"all", "JPEG XL", "SVT-AV1-PSY"}
        rules = []
        pattern = r'\("([^"]+)",\s*(\d+(?:\.\d+)?),\s*"([1-9]+\/[1-9]+|1)"\)'
        for re_match in re.finditer(pattern, rules_str):
            try:
                scope, threshold, target = re_match.groups()
                threshold = float(threshold)

                if scope not in valid_scopes:
                    raise ValueError(f"Unknown scope field. Available: {', '.join(valid_scopes)}")
                if threshold < 0:
                    raise ValueError("Invalid threshold field. Cannot be lower than 0.")
                if "/" in target:
                    num, den = map(int, target.split("/"))
                    if min(num, den) < 1:
                        raise ValueError("Invalid target field. Numerator and denominator must be 1 or higher.")
                elif target != "1":
                    raise ValueError("Invalid target field. Must be either 1 or a fraction (string).")

                rules.append(OptimizationRule(scope, threshold, target))
            except Exception as err:
                logging.error("[RAM Optimizer] Failed to parse optimization rule. %s. %s", re_match.group(0), err)
                continue

        return rules

    @classmethod
    def setOptimizationRulesStr(cls, rules_str: str) -> None:
        rules = cls.parseOptimizationRules(rules_str)
        cls.setOptimizationRules(rules)

        if rules:
            logging.info("[RAM Optimizer] Successfully parsed %s rules.", len(rules))
        else:
            logging.info("[RAM Optimizer] No rules found.")

    @staticmethod
    def _doesRuleApply(rule: OptimizationRule, file_format: str, avif_encoder: str) -> bool:
        is_jpeg_xl = file_format == "JPEG XL"
        is_svt_av1_psy = file_format == "AVIF" and avif_encoder == "SVT-AV1-PSY"

        if rule.scope == "all":
            return is_jpeg_xl or is_svt_av1_psy
        if rule.scope == "JPEG XL":
            return is_jpeg_xl
        if rule.scope == "SVT-AV1-PSY":
            return is_svt_av1_psy
        return False

    @classmethod
    def applicableRuleExists(cls, file_format: str, avif_encoder: str) -> bool:
        for rule in cls.rules:
            if cls._doesRuleApply(rule, file_format, avif_encoder):
                return True

        logging.info("[RAM Optimizer] No applicable rules found.")
        return False

    @classmethod
    def _getMaxWorkerCount(cls, current_res_mp: float, file_format: str, avif_encoder: str) -> int:
        for rule in sorted(cls.rules, key=lambda x: x.threshold, reverse=True):
            if current_res_mp >= rule.threshold and cls._doesRuleApply(rule, file_format, avif_encoder):
                if rule.target == "1":
                    return 1

                num, den = rule.target.split("/")
                try:
                    optimized_worker_count = int(cls.used_thread_count * int(num) // int(den))
                    return max(optimized_worker_count, 1)
                except Exception:
                    logging.error("[RAM Optimizer] Applying rule failed. (%s)", rule.target)
                    return cls.used_thread_count or 1

        return cls.used_thread_count or 1

    @classmethod
    def run(
        cls,
        thread_count_per_worker: int,
        src_image_path: str,
        dst_file_format: str,
        avif_encoder: str,
        jpeg_xl_effort: int,
        jpeg_xl_lossy_modular: bool,
        jpeg_xl_lossless: bool,
        jpeg_xl_intelligent_effort: bool,
    ) -> int:
        if cls.enabled is False:
            logging.error("[RAM Optimizer - run] Cannot run while disabled.")
            return thread_count_per_worker

        if cls.used_thread_count is None:
            logging.error("[RAM Optimizer - run] used_thread_count not set.")
            cls.setEnabled(False)
            return thread_count_per_worker

        if not cls.rules:
            cls.setEnabled(False)
            return thread_count_per_worker

        res_in_mp = convert.getImageResMp(src_image_path)
        if res_in_mp < 0:
            return thread_count_per_worker

        max_worker_count = cls._getMaxWorkerCount(res_in_mp, dst_file_format, avif_encoder)
        new_thread_count_per_worker = max(cls.used_thread_count // max_worker_count, 1)

        logging.info(
            "[RAM Optimizer] Max concurrent workers: %s; threads per worker: %s; src: %s; res: %s MP",
            max_worker_count,
            new_thread_count_per_worker,
            os.path.basename(src_image_path),
            round(res_in_mp, 2),
        )

        return new_thread_count_per_worker

    @staticmethod
    def isNecessary(
        dst_file_format: str,
        avif_encoder: str,
        jpeg_xl_effort: int,
        jpeg_xl_lossy_modular: bool,
        jpeg_xl_lossless: bool,
        jpeg_xl_intelligent_effort: bool,
    ) -> bool:
        if dst_file_format == "JPEG XL" and jpegXlHighRamUsage(
            jpeg_xl_effort,
            jpeg_xl_lossy_modular,
            jpeg_xl_lossless,
            jpeg_xl_intelligent_effort,
        ):
            return True

        if dst_file_format == "AVIF" and avif_encoder == "SVT-AV1-PSY":
            return True

        return False


def jpegXlHighRamUsage(effort: int, lossy_modular: bool, lossless: bool, intelligent_effort: bool) -> bool:
    if lossy_modular:
        return True
    if lossless and effort <= 9:
        return False
    if lossless and 10 > effort:
        return True
    if not lossless and effort <= 7 and not intelligent_effort:
        return False
    return True
