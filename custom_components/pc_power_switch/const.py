"""Constants for PC Power Switch."""

DOMAIN = "pc_power_switch"
PLATFORMS = ["switch"]

CONF_BROADCAST_ADDRESS = "broadcast_address"
CONF_SSH_USER = "ssh_user"
CONF_SSH_PORT = "ssh_port"
CONF_SSH_KEY_PATH = "ssh_key_path"
CONF_KNOWN_HOSTS_PATH = "known_hosts_path"
CONF_SUSPEND_COMMAND = "suspend_command"
CONF_POLL_INTERVAL = "poll_interval"
CONF_STRICT_HOST_KEY_CHECKING = "strict_host_key_checking"

DEFAULT_NAME = "PC"
DEFAULT_SSH_PORT = 22
DEFAULT_POLL_INTERVAL = 10
DEFAULT_SUSPEND_COMMAND = "sudo /usr/bin/systemctl suspend"

DATA_COORDINATOR = "coordinator"
