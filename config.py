"""Default configuration values for the deployment agent."""

IMAGE_NAME = "my-vue"
CONTAINER_NAME = "my-vue-container"
DEFAULT_PORT = 9528
DEFAULT_HOST = "0.0.0.0"
SERVICE_URL = "http://localhost:9528"
TEST_COMMAND = "npx jest tests/unit/utils/validate.spec.js"
MAX_REPAIR_ROUNDS = 3
HEALTH_CHECK_RETRIES = 10
HEALTH_CHECK_INTERVAL = 5
DEFAULT_NODE_IMAGE = "node:14-buster"
