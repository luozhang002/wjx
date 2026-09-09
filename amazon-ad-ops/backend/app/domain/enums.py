from enum import StrEnum


class Marketplace(StrEnum):
    US = "US"


class LifecycleStage(StrEnum):
    EXPLORATION = "exploration"
    PROMOTION = "promotion"
    GROWTH = "growth"
    STABLE = "stable"
    DEFENSE = "defense"
    CLEARANCE = "clearance"


class AutomationLevel(StrEnum):
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"


class ChangeSetStatus(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTING = "executing"
    EXECUTED = "executed"
    FAILED = "failed"
    OBSERVING = "observing"
    EVALUATED = "evaluated"


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DataSourceKey(StrEnum):
    LINGXING_OPENAPI = "lingxing_openapi"
    LINGXING_MCP = "lingxing_mcp"
    SELLERSPRITE = "sellersprite"
    CODEX = "codex"
