"""
Q-Migrate: Dynamic Rescheduling for Quantum-Safe Data Migration
under Joint Temporal and Operational Uncertainty.

A research framework for evaluating dynamic rescheduling under joint
temporal and operational uncertainty.
"""

__version__ = "0.1.0"
__author__ = "Samir Baladi"
__email__ = "gitdeeper@gmail.com"
__license__ = "MIT"

from .constraints import (
    DependencyGraph,
    InvalidDependencyGraph,
    ResourceAllocator,
)
from .scheduler import (
    Schedule,
    ScheduledTask,
    schedule,
    schedule_with_reservations,
)
from .rescheduler import (
    EmergencyReport,
    RescheduleResult,
    RunningTaskSnapshot,
    reschedule,
)
from .stability import (
    StabilityReport,
    compare_schedules,
)
from .state_model import (
    DEFAULT_M_SAFE_MONTHS,
    MigrationTask,
    NewInformationEvent,
    OperationalEvent,
    SimulationState,
    TaskStatus,
)

__all__ = [
    "__version__",
    "__author__",
    "__email__",
    "__license__",
    # constraints
    "DependencyGraph",
    "InvalidDependencyGraph",
    "ResourceAllocator",
    # scheduler
    "Schedule",
    "ScheduledTask",
    "schedule",
    "schedule_with_reservations",
    # rescheduler
    "EmergencyReport",
    "RescheduleResult",
    "RunningTaskSnapshot",
    "reschedule",
    # stability
    "StabilityReport",
    "compare_schedules",
    # state_model
    "DEFAULT_M_SAFE_MONTHS",
    "MigrationTask",
    "NewInformationEvent",
    "OperationalEvent",
    "SimulationState",
    "TaskStatus",
]
