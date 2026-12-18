"""Pin the automated test process to isolated offline persistence by default."""

import os

os.environ["LLM_MODE"] = "mock"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["FREE_ONLY_MODE"] = "true"
os.environ["ALLOW_PAID_API_USAGE"] = "false"
