#!/bin/bash
# Create the public demo server. Needs `az login` first. Costs money while it runs.
# Stop paying: az group delete -n shield-demo
set -euo pipefail
cd "$(dirname "$0")"
az group create -n shield-demo -l centralindia -o none
az vm create -g shield-demo -n shield-demo --image Ubuntu2404 --size Standard_B2s_v2 --admin-username shieldadmin \
  --generate-ssh-keys --nsg-rule NONE --public-ip-address-dns-name shield-demo --custom-data azure_cloud_init.sh -o none
az vm open-port -g shield-demo -n shield-demo --port 80,443 --priority 900 -o none
echo "Ready in about 5 minutes: https://shield-demo.centralindia.cloudapp.azure.com"
