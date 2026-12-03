"""Constants. Nothing here reads the network or the environment except HOME."""

import os

HOST = "127.0.0.1"  # loopback only, never 0.0.0.0
PORT = 8765

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_REPO_URL = "https://github.com/rancher/fleet-docs"
DOCS_DIR = os.path.join(ROOT, "docs-cache", "fleet-docs")
INDEX_FILE = os.path.join(ROOT, "docs-cache", "index.json")

# Docs files that describe Fleet resources (relative to docs/). Others are ignored.
DOC_FILES = (
    "ref-gitrepo.md", "helm-ops.md", "ref-bundle.md", "ref-fleet-yaml.md",
    "ref-crds.md", "gitrepo-targets.md", "gitrepo-content.md", "gitrepo-add.md",
    "bundle-add.md", "namespaces.md", "rollout.md", "scheduling.md",
    "cluster-group.md", "ref-status-fields.md", "concepts.md", "architecture.md",
)

MAX_DOC_BYTES = 2 * 1024 * 1024  # skip any single file larger than this
MAX_INTRO_CHARS = 600
GIT_TIMEOUT = 120

DATA_DIR = os.path.join(ROOT, "data")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")
MAX_HISTORY = 20

CRD_FILE = os.path.join(ROOT, "docs-cache", "crds", "schemas.json")
MAX_VALIDATE_BYTES = 64 * 1024

# "Create with AI": the only place an AI is called, always behind an explicit, reviewed consent
CLAUDE_BIN = os.environ.get("FLEETLENS_CLAUDE_BIN", "claude")
AI_TIMEOUT = 300
AI_BUDGET_USD = "2.00"
AI_MAX_OUTPUT = 200000
AI_MAX_PROMPT = 40000
AI_CONSENT_TTL = 600
AI_AUDIT_FILE = os.path.join(DATA_DIR, "ai-audit.log")
AI_MODELS = ("", "haiku", "sonnet", "opus")
