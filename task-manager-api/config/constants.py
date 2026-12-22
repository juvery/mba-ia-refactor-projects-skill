"""Constantes de domínio, usadas por models e controllers."""
STATUS_PENDING = 'pending'
STATUS_IN_PROGRESS = 'in_progress'
STATUS_DONE = 'done'
STATUS_CANCELLED = 'cancelled'
VALID_STATUSES = (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_DONE, STATUS_CANCELLED)
# Tasks nestes status nunca contam como atrasadas.
FINAL_STATUSES = (STATUS_DONE, STATUS_CANCELLED)

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2  # prioridades 1 e 2 são consideradas altas
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}

ROLE_USER = 'user'
ROLE_ADMIN = 'admin'
ROLE_MANAGER = 'manager'
VALID_ROLES = (ROLE_USER, ROLE_ADMIN, ROLE_MANAGER)
DEFAULT_ROLE = ROLE_USER

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200

# Maior inteiro que o SQLite guarda (64 bits com sinal); acima disso a consulta falha.
SQLITE_INT_MAX = 2**63 - 1
MIN_PASSWORD_LENGTH = 4
DEFAULT_COLOR = '#000000'
RECENT_ACTIVITY_DAYS = 7
