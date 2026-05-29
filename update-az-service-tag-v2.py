import json
import os
import requests

# ============================================================
# CONFIGURATION — All variables defined here
# ============================================================

CLIENT_ID     = os.environ["ZSCALER_CLIENT_ID"]
CLIENT_SECRET = os.environ["ZSCALER_CLIENT_SECRET"]
VANITY_DOMAIN = os.environ["ZSCALER_VANITY_DOMAIN"]
CLOUD         = os.environ.get("ZSCALER_CLOUD", "PRODUCTION")

# OneAPI audience — default works for most tenants
AUDIENCE = "https://api.zscaler.com"

# OneAPI service base URL — confirm in ZIdentity if your cloud differs
ONEAPI_BASE_URL = "https://api.zsapi.net"

# Input JSON filename (without .json extension) — file must be in same directory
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

# --- 2. Fetch OAuth 2.0 bearer token from ZIdentity ---
token_url = f"https://{VANITY_DOMAIN}.zslogin.net/oauth2/v1/token"
token_resp = requests.post(
    token_url,
    data={
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "audience": AUDIENCE,
    },
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    timeout=30,
)
token_resp.raise_for_status()
access_token = token_resp.json()["access_token"]
print("Got bearer token")

# Header sets
json_headers = {
    "Authorization": f"Bearer {access_token}",
    "Content-Type": "application/json",}

# --- 3. Look up existing group by name ---
group_name = f"AzServiceTag-{INPUT_NAME}"
list_url = f"{ONEAPI_BASE_URL}/zia/api/v1/ipDestinationGroups"

lookup_resp = requests.get(list_url, headers=json_headers, timeout=30)
lookup_resp.raise_for_status()
existing_groups = lookup_resp.json()

# Match by exact name (case-sensitive)
matched = next((g for g in existing_groups if g.get("name") == group_name), None)

# --- 4. Build common body ---
body = {
    "name": group_name,
    "type": "DSTN_IP",
    "addresses": addresses,
    "description": GROUP_DESCRIPTION,
    "ipCategories": [],
    "countries": [],
}

# --- 5. Decide POST (create) or PUT (update) ---
if matched:
    group_id = matched["id"]
    print(f"Found existing group '{group_name}' (id={group_id}) — updating with PUT")

    body["id"] = group_id
    update_url = f"{list_url}/{group_id}"
    write_resp = requests.put(update_url, headers=json_headers, json=body, timeout=30)
else:
    print(f"No existing group named '{group_name}' — creating with POST")
    write_resp = requests.post(list_url, headers=json_headers, json=body, timeout=30)

write_resp.raise_for_status()
result = write_resp.json()

action = "Updated" if matched else "Created"
print(f"\n✅ {action} IP Destination Group:")
print(f"   ID:        {result.get('id')}")
print(f"   Name:      {result.get('name')}")
print(f"   Addresses: {len(result.get('addresses', []))}")

# --- 6. Activate pending changes ---
activate_url = f"{ONEAPI_BASE_URL}/zia/api/v1/status/activate"
activate_resp = requests.post(activate_url, headers=json_headers, timeout=30)
activate_resp.raise_for_status()
activate_result = activate_resp.json()

print(f"\n✅ Activation triggered:")
print(f"   Status: {activate_result.get('status')}")
