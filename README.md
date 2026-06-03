# PC Power Switch for Home Assistant

Custom Home Assistant integration that exposes a single switch entity for a Linux PC:

- Turn on by Wake-on-LAN
- Turn off by SSH suspend command
- State from ICMP reachability

## Features

- Native UI setup with Config Flow
- Optional strict host key checking
- Per-device polling interval
- HACS-ready repository layout

## Installation (manual)

1. Copy `custom_components/pc_power_switch` into your HA `config/custom_components` folder.
2. Restart Home Assistant.
3. Go to Settings -> Devices & Services -> Add Integration.
4. Search for `PC Power Switch`.

## Installation (HACS)

1. Create a GitHub repository with this folder structure.
2. In HACS, add it as a Custom Repository (type: Integration).
3. Install `PC Power Switch` from HACS.
4. Restart Home Assistant.

## Required Debian setup

- The target user must be able to run suspend without password:

```bash
sudo visudo
# Add line (adapt user if needed):
%sudo ALL=(ALL) NOPASSWD: /usr/bin/systemctl suspend
```

- SSH key auth from Home Assistant to Debian must already be configured.
    - on HA 
    ```bash
    mkdir -p /config/.ssh
    chmod 700 /config/.ssh

    ssh-keyscan -H 192.168.1.100 >> /config/.ssh/known_hosts
    chmod 644 /config/.ssh/known_hosts 

    ssh-keygen -t ed25519 -f /config/.ssh/id_ed25519 -N ""
    chmod 600 /config/.ssh/id_ed25519
    chmod 644 /config/.ssh/id_ed25519.pub
    ```
    - copy public key (`/config/.ssh/id_ed25519.pub`)
    - on Debian PC
    ```bash
    echo 'PASTE_THE_KEY_HERE' >> ~/.ssh/authorized_keys
    chmod 600 ~/.ssh/authorized_keys
    ```

## Default suspend command

`sudo /usr/bin/systemctl suspend`

## Notes

- ICMP checks rely on the Python `icmplib` library.
- If your network blocks ICMP, state can remain unavailable/offline.

## Current working configuration

```yaml
wake_on_lan:

shell_command:
  pc_sleep: >-
    ssh -i /config/.ssh/id_ed25519
    -o BatchMode=yes
    -o StrictHostKeyChecking=yes
    -o UserKnownHostsFile=/config/.ssh/known_hosts
    samuel@192.168.1.100 "sudo /usr/bin/systemctl suspend"

template:
  - switch:
      - name: PC
        unique_id: pc_power
        icon: mdi:desktop-tower
        state: "{{ is_state('binary_sensor.pc_online', 'on') }}"
        turn_on:
          - action: wake_on_lan.send_magic_packet
            data:
              mac: "18:66:da:21:33:58"
              #broadcast_address: "192.168.1.255"
        turn_off:
          - action: shell_command.pc_sleep
```