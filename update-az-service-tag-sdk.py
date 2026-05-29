import json
import os
from zscaler import ZscalerClient

# Trust corporate root CA in addition to the public bundle
CA_BUNDLE = os.path.expanduser("~/.certs/combined-ca-bundle.pem")
os.environ["REQUESTS_CA_BUNDLE"] = CA_BUNDLE
os.environ["SSL_CERT_FILE"]      = CA_BUNDLE
os.environ["CURL_CA_BUNDLE"]     = CA_BUNDLE  # for any subprocess curl calls

# ============================================================
# CONFIGURATION — All variables defined here
# ============================================================

CLIENT_ID     = os.environ["ZSCALER_CLIENT_ID"]
CLIENT_SECRET = os.environ["ZSCALER_CLIENT_SECRET"]
VANITY_DOMAIN = os.environ["ZSCALER_VANITY_DOMAIN"]
CLOUD         = os.environ.get("ZSCALER_CLOUD", "PRODUCTION")

# Input JSON filename (without .json extension) — file must be in same directory - this matches the Azure Tag fetched
INPUT_NAME = "Sql.AustraliaEast"

# Destination group metadata
GROUP_DESCRIPTION = "Azure Service Tag IP ranges"

# ============================================================
# SCRIPT
# ============================================================

# --- 1. Load addresses from <INPUT_NAME>.json in the same directory ---
script_dir = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(script_dir, f"{INPUT_NAME}.json")

with open(file_path, "r") as f:
    data = json.load(f)

if isinstance(data, list):
    addresses = data
elif isinstance(data, dict) and "addresses" in data:
    addresses = data["addresses"]
else:
    raise ValueError(
        f"{file_path} must contain a JSON list or an object with an 'addresses' key"
    )

print(f"Loaded {len(addresses)} addresses from {INPUT_NAME}.json")

# --- 2. Initialise the Zscaler OneAPI client ---
config = {
    "clientId": CLIENT_ID,
    "clientSecret": CLIENT_SECRET,
    "vanityDomain": VANITY_DOMAIN,
    "cloud": CLOUD,
    "logging": {"enabled": False, "verbose": False},
}

with ZscalerClient(config) as client:
    zia = client.zia

    # --- 3. Look up existing group by name ---
    group_name = f"AzServiceTag-{INPUT_NAME}"

    groups, _, err = zia.cloud_firewall.list_ip_destination_groups()
    if err:
        raise RuntimeError(f"Failed to list IP destination groups: {err}")

    # Search the list for a group with our target name
    matched = None
    for g in groups:
        if g.name == group_name:
            matched = g
            break

    # matched is now either the group object, or None if no match

    # --- 4. Build common payload ---
    payload = {
        "name": group_name,
        "type": "DSTN_IP",
        "addresses": addresses,
        "description": GROUP_DESCRIPTION,
        "ip_categories": [],
        "countries": [],
    }

    # --- 5. Create or update ---
    if matched:
        print(f"Found existing group '{group_name}' (id={matched.id}) — updating")
        result, _, err = zia.cloud_firewall.update_ip_destination_group(
            group_id=matched.id,
            **payload,
        )
        action = "Updated"
    else:
        print(f"No existing group named '{group_name}' — creating")
        result, _, err = zia.cloud_firewall.add_ip_destination_group(**payload)
        action = "Created"

    if err:
        raise RuntimeError(f"Failed to {action.lower()} IP destination group: {err}")

    print(f"\n✅ {action} IP Destination Group:")
    print(f"   ID:        {result.id}")
    print(f"   Name:      {result.name}")
    print(f"   Addresses: {len(result.addresses or [])}")

    # --- 6. Activate pending changes ---
    activation, _, err = zia.activate.activate()
    if err:
        raise RuntimeError(f"Activation failed: {err}")

    print(f"\n✅ Activation triggered:")
    print(f"   Status: {activation.status}")
