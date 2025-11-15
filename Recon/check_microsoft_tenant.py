#!/usr/bin/env python3
"""
Script to check if a company uses Microsoft 365/Azure AD tenant
"""

import dns.resolver
import requests
import sys
from urllib.parse import quote


def check_mx_records(domain):
    """Check MX records for Microsoft 365 indicators"""
    print(f"\n[1] Checking MX records for {domain}...")
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        mx_records = []
        for rdata in answers:
            mx_host = str(rdata.exchange).lower()
            mx_records.append(mx_host)
            print(f"   Found MX: {mx_host}")
        
        # Check for Microsoft 365 MX patterns
        microsoft_patterns = [
            '.mail.protection.outlook.com',
            '.mail.protection.outlook.partner.microsoftonline.cn',  # China
            'outlook.com',
            'microsoftonline.com'
        ]
        
        for mx in mx_records:
            if any(pattern in mx for pattern in microsoft_patterns):
                print(f"   ✓ Microsoft 365 MX record detected: {mx}")
                return True
        
        print(f"   ✗ No Microsoft 365 MX records found")
        return False
    except dns.resolver.NXDOMAIN:
        print(f"   ✗ Domain not found")
        return False
    except dns.resolver.NoAnswer:
        print(f"   ✗ No MX records found")
        return False
    except Exception as e:
        print(f"   ✗ Error checking MX records: {e}")
        return False


def check_autodiscover(domain):
    """Check for Microsoft Autodiscover service"""
    print(f"\n[2] Checking Autodiscover for {domain}...")
    autodiscover_domains = [
        f'autodiscover.{domain}',
    ]
    
    # Try parent domain if subdomain
    domain_parts = domain.split('.')
    if len(domain_parts) > 2:
        parent_domain = '.'.join(domain_parts[-2:])
        autodiscover_domains.append(f'autodiscover.{parent_domain}')
    
    for autodiscover_domain in autodiscover_domains:
        try:
            answers = dns.resolver.resolve(autodiscover_domain, 'CNAME')
            for rdata in answers:
                cname = str(rdata.target).lower()
                print(f"   Found CNAME: {cname}")
                if 'microsoft' in cname or 'outlook' in cname or 'office365' in cname:
                    print(f"   ✓ Microsoft Autodiscover detected: {cname}")
                    return True
        except dns.resolver.NXDOMAIN:
            continue
        except dns.resolver.NoAnswer:
            continue
        except Exception:
            continue
    
    # Try HTTP autodiscover
    try:
        url = f"https://autodiscover.{domain}/autodiscover/autodiscover.xml"
        response = requests.get(url, timeout=5, allow_redirects=True, verify=False)
        if 'microsoft' in response.text.lower() or 'outlook' in response.text.lower():
            print(f"   ✓ Microsoft Autodiscover HTTP endpoint detected")
            return True
    except Exception:
        pass
    
    print(f"   ✗ No Microsoft Autodiscover found")
    return False


def check_openid_discovery(domain):
    """Check Microsoft OpenID Connect discovery endpoint"""
    print(f"\n[3] Checking OpenID Connect discovery for {domain}...")
    
    # Try common Microsoft 365 discovery endpoints
    discovery_urls = [
        f"https://login.microsoftonline.com/{domain}/.well-known/openid-configuration",
        f"https://login.microsoftonline.com/{quote(domain)}/.well-known/openid-configuration",
        f"https://login.microsoftonline.com/{domain}/v2.0/.well-known/openid-configuration",
    ]
    
    tenant_info = {}
    
    for url in discovery_urls:
        try:
            response = requests.get(url, timeout=5, verify=True)
            if response.status_code == 200:
                data = response.json()
                if 'issuer' in data and 'microsoft' in data['issuer'].lower():
                    print(f"   ✓ Microsoft tenant found!")
                    print(f"   Issuer: {data.get('issuer', 'N/A')}")
                    print(f"   Authorization endpoint: {data.get('authorization_endpoint', 'N/A')}")
                    
                    # Extract tenant ID from issuer
                    issuer = data.get('issuer', '')
                    # Issuer format: https://login.microsoftonline.com/{tenant-id}/v2.0
                    # or https://login.microsoftonline.com/{tenant-id}
                    if 'login.microsoftonline.com' in issuer:
                        parts = issuer.replace('https://login.microsoftonline.com/', '').split('/')
                        if parts:
                            tenant_id = parts[0]
                            # Check if it's a GUID (tenant ID) or domain name
                            if len(tenant_id) == 36 and tenant_id.count('-') == 4:
                                tenant_info['tenant_id'] = tenant_id
                            else:
                                # It's a domain name, try to get tenant ID from another endpoint
                                tenant_info['federation_name'] = tenant_id
                    
                    # Try to get tenant ID using domain
                    try:
                        tenant_id_url = f"https://login.microsoftonline.com/{domain}/.well-known/openid-configuration"
                        tenant_response = requests.get(tenant_id_url, timeout=5, verify=True)
                        if tenant_response.status_code == 200:
                            tenant_data = tenant_response.json()
                            issuer = tenant_data.get('issuer', '')
                            if 'login.microsoftonline.com' in issuer:
                                parts = issuer.replace('https://login.microsoftonline.com/', '').split('/')
                                if parts and len(parts[0]) == 36 and parts[0].count('-') == 4:
                                    tenant_info['tenant_id'] = parts[0]
                    except:
                        pass
                    
                    return True, tenant_info
        except requests.exceptions.RequestException:
            continue
        except Exception:
            continue
    
    print(f"   ✗ No Microsoft OpenID Connect discovery endpoint found")
    return False, {}


def get_tenant_info(domain):
    """Get tenant information including tenant ID and federation name"""
    tenant_info = {
        'domain': domain,
        'federation_name': None,
        'tenant_id': None
    }
    
    # Try to get tenant ID from OpenID discovery endpoint
    try:
        url = f"https://login.microsoftonline.com/{domain}/.well-known/openid-configuration"
        response = requests.get(url, timeout=5, verify=True)
        if response.status_code == 200:
            data = response.json()
            issuer = data.get('issuer', '')
            
            if 'login.microsoftonline.com' in issuer:
                parts = issuer.replace('https://login.microsoftonline.com/', '').split('/')
                if parts:
                    identifier = parts[0]
                    # Check if it's a GUID (tenant ID)
                    if len(identifier) == 36 and identifier.count('-') == 4:
                        tenant_info['tenant_id'] = identifier
                        tenant_info['federation_name'] = domain
                    else:
                        # It's a domain name (federation name)
                        tenant_info['federation_name'] = identifier
                        
                        # Try to get tenant ID using the federation name
                        try:
                            tenant_url = f"https://login.microsoftonline.com/{identifier}/.well-known/openid-configuration"
                            tenant_response = requests.get(tenant_url, timeout=5, verify=True)
                            if tenant_response.status_code == 200:
                                tenant_data = tenant_response.json()
                                tenant_issuer = tenant_data.get('issuer', '')
                                if 'login.microsoftonline.com' in tenant_issuer:
                                    tenant_parts = tenant_issuer.replace('https://login.microsoftonline.com/', '').split('/')
                                    if tenant_parts and len(tenant_parts[0]) == 36 and tenant_parts[0].count('-') == 4:
                                        tenant_info['tenant_id'] = tenant_parts[0]
                        except:
                            pass
    except:
        pass
    
    # If we still don't have tenant ID, try Microsoft Graph API
    if not tenant_info['tenant_id']:
        try:
            # Try to get tenant ID from common endpoint
            graph_url = f"https://login.microsoftonline.com/{domain}/v2.0/.well-known/openid-configuration"
            response = requests.get(graph_url, timeout=5, verify=True)
            if response.status_code == 200:
                data = response.json()
                issuer = data.get('issuer', '')
                if 'login.microsoftonline.com' in issuer:
                    parts = issuer.replace('https://login.microsoftonline.com/', '').split('/')
                    if parts and len(parts[0]) == 36 and parts[0].count('-') == 4:
                        tenant_info['tenant_id'] = parts[0]
                        if not tenant_info['federation_name']:
                            tenant_info['federation_name'] = domain
        except:
            pass
    
    return tenant_info


def check_login_page(domain):
    """Check if Microsoft 365 login page accepts the domain"""
    print(f"\n[4] Checking Microsoft 365 login page for {domain}...")
    
    # Try to access the login page with the domain
    login_url = f"https://login.microsoftonline.com/{domain}"
    try:
        response = requests.get(login_url, timeout=5, allow_redirects=True, verify=True)
        # If we get redirected or get a valid response, it might be a tenant
        if response.status_code in [200, 302]:
            # Check if the response contains Microsoft login indicators
            if 'microsoft' in response.url.lower() or 'login.microsoftonline.com' in response.url:
                print(f"   ✓ Microsoft login page accessible for domain")
                print(f"   URL: {response.url}")
                return True
    except Exception as e:
        pass
    
    print(f"   ✗ Could not verify via login page")
    return False


def check_dns_txt_records(domain):
    """Check DNS TXT records for Microsoft 365 verification"""
    print(f"\n[5] Checking DNS TXT records for {domain}...")
    try:
        answers = dns.resolver.resolve(domain, 'TXT')
        for rdata in answers:
            txt_record = ' '.join([str(t) for t in rdata.strings])
            if 'microsoft' in txt_record.lower() or 'ms=' in txt_record.lower():
                print(f"   ✓ Microsoft-related TXT record found: {txt_record}")
                return True
    except Exception:
        pass
    
    print(f"   ✗ No Microsoft-related TXT records found")
    return False


def main():
    if len(sys.argv) < 2:
        print("Usage: python check_microsoft_tenant.py <domain>")
        print("Example: python check_microsoft_tenant.py example.com")
        sys.exit(1)
    
    domain = sys.argv[1].lower().strip()
    if domain.startswith('http://') or domain.startswith('https://'):
        from urllib.parse import urlparse
        domain = urlparse(domain).netloc
    
    print(f"=" * 60)
    print(f"Checking if {domain} uses Microsoft 365/Azure AD tenant")
    print(f"=" * 60)
    
    results = []
    
    # Run all checks
    results.append(("MX Records", check_mx_records(domain)))
    results.append(("Autodiscover", check_autodiscover(domain)))
    
    # OpenID Discovery returns tuple (result, tenant_info)
    openid_result, openid_tenant_info = check_openid_discovery(domain)
    results.append(("OpenID Discovery", openid_result))
    
    results.append(("Login Page", check_login_page(domain)))
    results.append(("DNS TXT Records", check_dns_txt_records(domain)))
    
    # Calculate positive checks
    positive_checks = sum(1 for _, result in results if result)
    
    # Get tenant information if any check found something
    tenant_info = None
    if positive_checks > 0:
        tenant_info = get_tenant_info(domain)
        # Merge any additional info from openid_tenant_info
        if openid_tenant_info:
            if 'tenant_id' in openid_tenant_info and not tenant_info['tenant_id']:
                tenant_info['tenant_id'] = openid_tenant_info['tenant_id']
            if 'federation_name' in openid_tenant_info and not tenant_info['federation_name']:
                tenant_info['federation_name'] = openid_tenant_info['federation_name']
    
    # Summary
    print(f"\n{'=' * 60}")
    print("SUMMARY")
    print(f"{'=' * 60}")
    
    for check_name, result in results:
        status = "✓ YES" if result else "✗ NO"
        print(f"{check_name:20} : {status}")
    
    print(f"\nTotal positive indicators: {positive_checks}/{len(results)}")
    
    if positive_checks > 0:
        print(f"\n✓ This domain appears to use Microsoft 365/Azure AD")
        
        # Print tenant information if available
        if tenant_info:
            print(f"\n{'=' * 60}")
            print("TENANT INFORMATION")
            print(f"{'=' * 60}")
            print(f"Domain Name      : {tenant_info['domain']}")
            if tenant_info['federation_name']:
                print(f"Federation Name  : {tenant_info['federation_name']}")
            else:
                print(f"Federation Name  : N/A")
            if tenant_info['tenant_id']:
                print(f"Tenant ID        : {tenant_info['tenant_id']}")
            else:
                print(f"Tenant ID        : N/A")
    else:
        print(f"\n✗ No clear indicators of Microsoft 365/Azure AD usage found")
        print("  (Note: This doesn't definitively mean they don't use it)")


if __name__ == "__main__":
    # Suppress SSL warnings for autodiscover check
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    main()

