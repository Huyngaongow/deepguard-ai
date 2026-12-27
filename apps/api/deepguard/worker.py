"""Run one local worker per process. No public listening socket."""

import logging
import time

from sqlalchemy.exc import SQLAlchemyError

from .db import Settings, database
from .orchestrator import process_one


def main() -> None:
    engine = database(Settings())
    if engine is None:
        raise SystemExit("DATABASE_URL is required")
    try:
        while True:
            try:
                if not process_one(engine):
                    time.sleep(0.5)
            except SQLAlchemyError:
                logging.warning("Worker database unavailable, retrying")
                time.sleep(3)
    except KeyboardInterrupt:
        pass
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
