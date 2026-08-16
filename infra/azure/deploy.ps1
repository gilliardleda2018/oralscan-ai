[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[a-z0-9]{4,12}$')]
    [string]$Suffix,

    [Parameter(Mandatory)]
    [string]$Location,

    [string]$ResourceGroup = "oralscan-$Suffix-rg",
    [string]$FrontendOrigin = "https://oralscan-ai-research.gilliardleda.chatgpt.site",
    [string]$ImageTag = "0.9.0"
)

$ErrorActionPreference = "Stop"
$requiredSecrets = @(
    "ORALSCAN_POSTGRES_ADMIN_PASSWORD",
    "ORALSCAN_JWT_SECRET",
    "ORALSCAN_STORAGE_SIGNING_SECRET",
    "ORALSCAN_AUTH_USERS_JSON"
)
foreach ($name in $requiredSecrets) {
    $value = [Environment]::GetEnvironmentVariable($name)
    if ([string]::IsNullOrWhiteSpace($value)) {
        throw "Configure a variável $name antes da implantação."
    }
}
if ($env:ORALSCAN_JWT_SECRET.Length -lt 32 -or $env:ORALSCAN_STORAGE_SIGNING_SECRET.Length -lt 32) {
    throw "Os segredos JWT e de storage devem ter pelo menos 32 caracteres."
}
try {
    $users = $env:ORALSCAN_AUTH_USERS_JSON | ConvertFrom-Json
} catch {
    throw "ORALSCAN_AUTH_USERS_JSON não contém JSON válido."
}
if ($users.PSObject.Properties.Name.Count -lt 1) {
    throw "ORALSCAN_AUTH_USERS_JSON deve conter ao menos uma conta."
}

$account = az account show --only-show-errors --output json 2>$null | ConvertFrom-Json
if (-not $account) {
    throw "Entre no Azure CLI com 'az login' e selecione a assinatura antes de continuar."
}

$appName = "oralscan-api-$Suffix"
$environmentName = "oralscan-env-$Suffix"
$registryName = "oralscanacr$Suffix"
$storageName = "oralscanfiles$Suffix"
$postgresName = "oralscan-pg-$Suffix"
$vnetName = "oralscan-vnet-$Suffix"
$postgresSubnet = "postgres"
$appsSubnet = "containerapps"
$shareName = "private-images"
$image = "$registryName.azurecr.io/oralscan-api:$ImageTag"
$postgresUser = "oralscanadmin"

az extension add --name containerapp --upgrade --only-show-errors | Out-Null
az group create --name $ResourceGroup --location $Location --only-show-errors | Out-Null
az network vnet create --resource-group $ResourceGroup --location $Location `
    --name $vnetName --address-prefixes 10.42.0.0/16 --only-show-errors | Out-Null
az network vnet subnet create --resource-group $ResourceGroup --vnet-name $vnetName `
    --name $postgresSubnet --address-prefixes 10.42.0.0/24 `
    --delegations Microsoft.DBforPostgreSQL/flexibleServers --only-show-errors | Out-Null
az network vnet subnet create --resource-group $ResourceGroup --vnet-name $vnetName `
    --name $appsSubnet --address-prefixes 10.42.2.0/23 `
    --delegations Microsoft.App/environments --only-show-errors | Out-Null

az postgres flexible-server create --resource-group $ResourceGroup --location $Location `
    --name $postgresName --admin-user $postgresUser `
    --admin-password $env:ORALSCAN_POSTGRES_ADMIN_PASSWORD --version 17 `
    --tier Burstable --sku-name Standard_B1ms --storage-size 32 `
    --backup-retention 7 --vnet $vnetName --subnet $postgresSubnet `
    --database-name oralscan --yes --only-show-errors | Out-Null

az acr create --resource-group $ResourceGroup --location $Location --name $registryName `
    --sku Basic --admin-enabled true --only-show-errors | Out-Null
az acr build --registry $registryName --image "oralscan-api:$ImageTag" `
    --file Dockerfile . --only-show-errors | Out-Null

az storage account create --resource-group $ResourceGroup --location $Location `
    --name $storageName --kind StorageV2 --sku Standard_LRS `
    --https-only true --min-tls-version TLS1_2 --allow-blob-public-access false `
    --only-show-errors | Out-Null
az storage share-rm create --resource-group $ResourceGroup --storage-account $storageName `
    --name $shareName --quota 100 --enabled-protocols SMB --only-show-errors | Out-Null

$appsSubnetId = az network vnet subnet show --resource-group $ResourceGroup `
    --vnet-name $vnetName --name $appsSubnet --query id --output tsv --only-show-errors
az containerapp env create --resource-group $ResourceGroup --location $Location `
    --name $environmentName --infrastructure-subnet-resource-id $appsSubnetId `
    --only-show-errors | Out-Null
$storageKey = az storage account keys list --resource-group $ResourceGroup `
    --account-name $storageName --query '[0].value' --output tsv --only-show-errors
az containerapp env storage set --resource-group $ResourceGroup --name $environmentName `
    --storage-name privateimages --storage-type AzureFile --access-mode ReadWrite `
    --azure-file-account-name $storageName --azure-file-account-key $storageKey `
    --azure-file-share-name $shareName --only-show-errors | Out-Null

$registryUser = az acr credential show --name $registryName --query username --output tsv
$registryPassword = az acr credential show --name $registryName --query 'passwords[0].value' --output tsv
$escapedPassword = [Uri]::EscapeDataString($env:ORALSCAN_POSTGRES_ADMIN_PASSWORD)
$databaseUrl = "postgresql+psycopg://${postgresUser}:${escapedPassword}@${postgresName}.postgres.database.azure.com:5432/oralscan?sslmode=require"

az containerapp create --resource-group $ResourceGroup --name $appName `
    --environment $environmentName --image $image --ingress external --target-port 8000 `
    --registry-server "$registryName.azurecr.io" --registry-username $registryUser `
    --registry-password $registryPassword --min-replicas 1 --max-replicas 1 `
    --secrets "database-url=$databaseUrl" "jwt-secret=$env:ORALSCAN_JWT_SECRET" `
        "storage-signing-secret=$env:ORALSCAN_STORAGE_SIGNING_SECRET" `
        "auth-users=$env:ORALSCAN_AUTH_USERS_JSON" `
    --env-vars APP_ENV=production DATABASE_URL=secretref:database-url `
        JWT_SECRET=secretref:jwt-secret STORAGE_SIGNING_SECRET=secretref:storage-signing-secret `
        AUTH_USERS_JSON=secretref:auth-users "CORS_ALLOWED_ORIGINS=$FrontendOrigin" `
    --only-show-errors | Out-Null

$templatePath = Join-Path $PSScriptRoot "containerapp.template.yaml"
$generatedPath = Join-Path ([IO.Path]::GetTempPath()) "oralscan-containerapp-$Suffix.yaml"
$yaml = Get-Content -Raw -LiteralPath $templatePath
$yaml = $yaml.Replace("__APP_NAME__", $appName)
$yaml = $yaml.Replace("__IMAGE__", $image)
$yaml = $yaml.Replace("__FRONTEND_ORIGIN__", $FrontendOrigin)
try {
    Set-Content -LiteralPath $generatedPath -Value $yaml -Encoding utf8
    az containerapp update --resource-group $ResourceGroup --name $appName `
        --yaml $generatedPath --only-show-errors | Out-Null
} finally {
    Remove-Item -LiteralPath $generatedPath -Force -ErrorAction SilentlyContinue
}

$fqdn = az containerapp show --resource-group $ResourceGroup --name $appName `
    --query properties.configuration.ingress.fqdn --output tsv --only-show-errors
[PSCustomObject]@{
    ApiUrl = "https://$fqdn"
    ReadinessUrl = "https://$fqdn/ready"
    ResourceGroup = $ResourceGroup
    Location = $Location
}
