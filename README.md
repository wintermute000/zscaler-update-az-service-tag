# zscaler-update-az-service-tag
Scripts to pull IPv4 Azure Service Tags from Microsoft and push into Zscaler Internet Access as a IPv4 Destination Group.

1.) Get JSON formatted list of IP addresses. The filename will be <service tag name\>.json

```console
python3 get-service-tag.py <azure service tag e.g. Sql.AustraliaEast>
```

2.) Push to ZIA via REST (update-az-service-tag-v2.py) or SDK (update-az-service-tag-sdk.py)

Option 1: 

```console
python3 update-az-service-tag-v2.py
```

Option 2: Requires installation of Zscaler OneAPI SDK 

```console
python3 update-az-service-tag-sdk.py
```

The scripts are designed to create an object named AzServiceTag-<service tag name\>. If the object already exists, then the contents are updated in-place with the contents of the JSON file obtained in step 1. The change is also activated.

Pass in environment via following variables:

```console
export ZSCALER_CLIENT_ID="xxxxx"
export ZSCALER_CLIENT_SECRET="xxxxx"
export ZSCALER_VANITY_DOMAIN="xxxxx"
export ZSCALER_CLOUD="PRODUCTION"
```

For documentation on setting up API environment (API client ID, key etc.) and / or SDK - https://automate.zscaler.com/docs/tools/oneapiintro
