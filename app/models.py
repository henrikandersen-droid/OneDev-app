from dataclasses import dataclass
from datetime import datetime


@dataclass
class Job:
    id: str
    kunde: str
    adresse: str
    tidspunkt: datetime
    type: str
    status: str = "planlagt"  # planlagt | pågår | ferdig
    