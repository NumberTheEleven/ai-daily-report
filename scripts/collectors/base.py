import argparse
import json
import logging
import sys
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import config

logger = logging.getLogger(__name__)


@dataclass
class CollectorResult:
    source: str
    items: list[dict[str, Any]]
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "items": self.items,
            "errors": self.errors,
        }


class BaseCollector:
    """采集模块基类。子类实现 collect() 方法。"""

    def collect(self, target_date: date | None = None) -> CollectorResult:
        raise NotImplementedError

    def run(self, target_date: date | None = None) -> CollectorResult:
        last_error = None
        for attempt in range(config.COLLECTOR_RETRIES + 1):
            try:
                return self.collect(target_date=target_date)
            except Exception as e:
                last_error = e
                logger.warning(
                    "%s attempt %d failed: %s", self.__class__.__name__, attempt + 1, e
                )
                if attempt < config.COLLECTOR_RETRIES:
                    import time

                    time.sleep(config.COLLECTOR_RETRY_DELAY)
        logger.error("%s failed after all retries: %s", self.__class__.__name__, last_error)
        return CollectorResult(
            source=self.__class__.__name__,
            items=[],
            errors=[f"Collector failed after {config.COLLECTOR_RETRIES + 1} attempts: {last_error}"],
        )


def cli_main(collector_class: type[BaseCollector]):
    """标准 CLI 入口：解析 --date 参数，运行采集器，输出 JSON 到 stdout。"""
    parser = argparse.ArgumentParser(description=f"Run {collector_class.__name__}")
    parser.add_argument("--date", type=str, default=None,
                        help="Target date in YYYY-MM-DD (default: today)")
    parser.add_argument("--pretty", action="store_true",
                        help="Pretty-print JSON output")
    args = parser.parse_args()

    target_date = date.fromisoformat(args.date) if args.date else date.today()

    logging.basicConfig(
        level=logging.WARNING,
        format="%(levelname)s: %(message)s",
    )

    collector = collector_class()
    result = collector.run(target_date=target_date)

    indent = 2 if args.pretty else None
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=indent))

    if result.errors:
        sys.exit(1)
