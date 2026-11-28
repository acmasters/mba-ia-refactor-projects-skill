TASK_STATUSES = ("pending", "in_progress", "done", "cancelled")
FINISHED_STATUSES = ("done", "cancelled")

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2
PRIORITY_LABELS = {1: "critical", 2: "high", 3: "medium", 4: "low", 5: "minimal"}

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200

USER_ROLES = ("user", "admin", "manager")
DEFAULT_ROLE = "user"
MIN_PASSWORD_LENGTH = 4
EMAIL_PATTERN = r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$"

DEFAULT_COLOR = "#000000"
COLOR_PATTERN = r"^#[0-9a-fA-F]{6}$"

RECENT_DAYS = 7
