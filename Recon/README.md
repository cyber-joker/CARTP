# Microsoft Tenant Checker

A Python script to check if a company/domain uses Microsoft 365 (Azure AD/Entra ID) tenant.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python check_microsoft_tenant.py <domain>
```

Example:
```bash
python check_microsoft_tenant.py microsoft.com
python check_microsoft_tenant.py example.com
```

## What it checks

1. **MX Records**: Looks for Microsoft 365 email MX records (e.g., `*.mail.protection.outlook.com`)
2. **Autodiscover**: Checks for Microsoft Autodiscover service (DNS CNAME and HTTP endpoints)
3. **OpenID Connect Discovery**: Queries Microsoft's OpenID Connect discovery endpoint
4. **Login Page**: Attempts to access Microsoft 365 login page for the domain
5. **DNS TXT Records**: Checks for Microsoft-related TXT records

## How it works

The script performs multiple checks to determine if a domain is configured with Microsoft 365:

- **MX Records**: Microsoft 365 uses specific MX record patterns for email routing
- **Autodiscover**: Microsoft clients use autodiscover services for automatic configuration
- **OpenID Discovery**: Microsoft provides OpenID Connect discovery endpoints for tenant verification
- **Login Page**: Microsoft 365 login pages are tenant-specific
- **TXT Records**: Some Microsoft services use TXT records for verification

## Output

The script provides:
- Detailed results for each check
- A summary showing which indicators were found
- A final determination if the domain uses Microsoft 365

## Limitations

- Some checks may fail due to network restrictions or DNS caching
- A domain might use Microsoft services without all indicators being present
- False negatives are possible if the domain uses Microsoft services but doesn't have standard configurations
- Requires internet connectivity and DNS resolution

