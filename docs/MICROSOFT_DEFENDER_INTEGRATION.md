# Microsoft Defender for Endpoint Integration Guide

This guide covers how to set up connectivity between Epidigitalogy Modern and Microsoft Defender for Endpoint (MDE) using the security API and webhooks.

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Azure AD Application Setup](#azure-ad-application-setup)
3. [API Configuration](#api-configuration)
4. [Webhook Setup](#webhook-setup)
5. [Plugin Implementation](#plugin-implementation)
6. [Testing Integration](#testing-integration)
7. [Troubleshooting](#troubleshooting)

## 🔧 Prerequisites

### Required Access
- **Azure Subscription** with appropriate permissions
- **Microsoft Defender for Endpoint** license (P1 or P2)
- **Security Administrator** or **Global Administrator** role
- **API permissions** to create Azure AD applications

### Required Information
- **Tenant ID** (Azure AD directory ID)
- **Client ID** (Application ID)
- **Client Secret** (for authentication)
- **API permissions** for Defender for Endpoint

## 🏗️ Azure AD Application Setup

### Step 1: Create Azure AD Application

1. **Navigate to Azure Active Directory**
   ```
   Azure Portal → Azure Active Directory → App registrations → New registration
   ```

2. **Configure Application Registration**
   - **Name**: `Epidigitalogy Modern Integration`
   - **Supported account types**: Accounts in this organizational directory only
   - **Redirect URI**: `http://localhost:8000/auth/callback` (for development)

3. **Note Application IDs**
   - **Application (client) ID**: Copy this for configuration
   - **Directory (tenant) ID**: Copy this for configuration
   - **Object ID**: Note for permissions configuration

### Step 2: Configure API Permissions

1. **Add API Permissions**
   ```
   App registrations → [Your App] → API permissions → Add a permission
   ```

2. **Required Microsoft Graph Permissions**
   - `Microsoft Graph → Application permissions`
     - `SecurityEvents.Read.All`
     - `SecurityActions.ReadWrite.All`

3. **Required Defender for Endpoint Permissions**
   - `Windowsdef ATP → Application permissions`
     - `Windows ATP.ReadWrite.All`
     - `Windows ATP.Read.All`

4. **Grant Admin Consent**
   - Click "Grant admin consent for [Your Organization]"
   - Confirm the permission grants

### Step 3: Create Client Secret

1. **Generate Client Secret**
   ```
   App registrations → [Your App] → Certificates & secrets → New client secret
   ```

2. **Configure Secret**
   - **Description**: `Epidigitalogy Modern Integration Secret`
   - **Expires**: Choose appropriate expiration (recommended: 1-2 years)
   - **Copy the secret value immediately** (it won't be shown again)

## 🔧 API Configuration

### Environment Setup

Create `.env` file in the backend directory:

```env
# Microsoft Defender for Endpoint Configuration
MDE_TENANT_ID=your-tenant-id-here
MDE_CLIENT_ID=your-client-id-here
MDE_CLIENT_SECRET=***
MDE_API_BASE_URL=https://api.securitycenter.microsoft.com

# Optional: Custom configuration
MDE_API_TIMEOUT=30
MDE_RETRY_ATTEMPTS=3
MDE_WEBHOOK_SECRET=*** webhook-secret-here>
```

### Configuration Class

Create `backend/app/config_mde.py`:

```python
from pydantic_settings import BaseSettings
from typing import Optional

class MDESettings(BaseSettings):
    """Microsoft Defender for Endpoint configuration"""
    
    tenant_id: str
    client_id: str
    client_secret: str
    api_base_url: str = "https://api.securitycenter.microsoft.com"
    api_timeout: int = 30
    retry_attempts: int = 3
    webhook_secret: Optional[str] = None
    
    class Config:
        env_file = ".env"
        env_prefix = "MDE_"

# Global settings instance
mde_settings = MDESettings()
```

## 🔄 Plugin Implementation

### Microsoft Defender for Endpoint Plugin

Create `backend/app/plugins/mde.py`:

```python
import asyncio
import aiohttp
import jwt
import time
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging
from .base import EventSourcePlugin, UnifiedEvent
from ..config_mde import mde_settings

logger = logging.getLogger(__name__)

class MicrosoftDefenderForEndpointPlugin(EventSourcePlugin):
    """Microsoft Defender for Endpoint integration plugin"""
    
    def __init__(self):
        super().__init__()
        self._token = None
        self._token_expires = None
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=mde_settings.api_timeout)
            )
        return self._session
    
    async def _get_access_token(self) -> str:
        """Get or refresh Azure AD access token"""
        current_time = time.time()
        
        # Check if we have a valid token
        if (self._token and self._token_expires and 
            current_time < self._token_expires - 300):  # 5 min buffer
            return self._token
        
        # Request new token
        token_url = f"https://login.microsoftonline.com/{mde_settings.tenant_id}/oauth2/v2.0/token"
        
        token_data = {
            'client_id': mde_settings.client_id,
            'client_secret': mde_settings.client_secret,
            'scope': 'https://securitycenter.microsoft.com/.default',
            'grant_type': 'client_credentials'
        }
        
        session = await self._get_session()
        
        try:
            async with session.post(token_url, data=token_data) as response:
                if response.status == 200:
                    token_response = await response.json()
                    self._token = token_response['access_token']
                    self._token_expires = current_time + token_response.get('expires_in', 3600)
                    logger.info("Successfully obtained MDE access token")
                    return self._token
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to obtain MDE access token: {response.status} - {error_text}")
                    raise Exception(f"Token request failed: {response.status}")
        except Exception as e:
            logger.error(f"Error obtaining MDE access token: {e}")
            raise
    
    async def _make_api_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make authenticated request to MDE API"""
        token = await self._get_access_token()
        url = f"{mde_settings.api_base_url}{endpoint}"
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        session = await self._get_session()
        
        for attempt in range(mde_settings.retry_attempts):
            try:
                async with session.request(method, url, headers=headers, **kwargs) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 401:
                        # Token might be expired, refresh and retry
                        self._token = None
                        self._token_expires = None
                        if attempt < mde_settings.retry_attempts - 1:
                            continue
                    else:
                        error_text = await response.text()
                        logger.error(f"MDE API request failed: {response.status} - {error_text}")
                        response.raise_for_status()
            except Exception as e:
                if attempt == mde_settings.retry_attempts - 1:
                    raise
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        raise Exception("Max retries exceeded for MDE API request")
    
    async def get_machine_list(self) -> List[Dict[str, Any]]:
        """Get list of managed machines"""
        try:
            response = await self._make_api_request('GET', '/api/machines')
            return response.get('value', [])
        except Exception as e:
            logger.error(f"Error fetching machine list: {e}")
            return []
    
    async def get_alerts(self, start_time: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Get security alerts"""
        try:
            params = {}
            if start_time:
                params['startTime'] = start_time.isoformat()
            
            response = await self._make_api_request('GET', '/api/alerts', params=params)
            return response.get('value', [])
        except Exception as e:
            logger.error(f"Error fetching alerts: {e}")
            return []
    
    async def get_machine_actions(self, machine_id: str) -> List[Dict[str, Any]]:
        """Get machine actions/initiative state"""
        try:
            response = await self._make_api_request('GET', f'/api/machines/{machine_id}/actions')
            return response.get('value', [])
        except Exception as e:
            logger.error(f"Error fetching machine actions: {e}")
            return []
    
    def get_source_name(self) -> str:
        """Return source identifier"""
        return "microsoft_defender_for_endpoint"
    
    async def parse_event(self, raw_event: Dict[str, Any]) -> UnifiedEvent:
        """Parse MDE event into unified format"""
        try:
            # Extract basic information
            alert_id = raw_event.get('id', '')
            title = raw_event.get('title', '')
            description = raw_event.get('description', '')
            
            # Parse severity
            severity_raw = raw_event.get('severity', 'informational')
            severity = self._map_severity(severity_raw)
            
            # Parse timestamp
            timestamp_str = raw_event.get('dateTime', '')
            if timestamp_str:
                try:
                    timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                except:
                    timestamp = datetime.utcnow()
            else:
                timestamp = datetime.utcnow()
            
            # Extract machine information
            machine_id = raw_event.get('machineId', '')
            machine_name = raw_event.get('computerDnsName', '')
            
            # Extract user information
            user_name = raw_event.get('userAccount', {})
            if isinstance(user_name, dict):
                user_upn = user_name.get('accountName', '')
                user_sid = user_name.get('sid', '')
            else:
                user_upn = str(user_name)
                user_sid = ''
            
            # Create unified event
            unified_event = UnifiedEvent(
                event_id=f"mde_{alert_id}",
                timestamp=timestamp,
                source_system="microsoft_defender_for_endpoint",
                host_id=machine_id,
                hostname=machine_name,
                event_type="security_alert",
                severity=severity,
                threat_name=title,
                description=description,
                user_id=user_sid,
                username=user_upn,
                raw_data=raw_event
            )
            
            return unified_event
            
        except Exception as e:
            logger.error(f"Error parsing MDE event: {e}")
            # Return a minimal unified event on error
            return UnifiedEvent(
                event_id=f"mde_error_{int(time.time())}",
                timestamp=datetime.utcnow(),
                source_system="microsoft_defender_for_endpoint",
                event_type="parse_error",
                severity="medium",
                raw_data={'error': str(e), 'original': raw_event}
            )
    
    def _map_severity(self, mde_severity: str) -> str:
        """Map MDE severity to our unified severity scale"""
        severity_map = {
            'informational': 'low',
            'low': 'low',
            'medium': 'medium',
            'high': 'high',
            'critical': 'critical'
        }
        return severity_map.get(mde_severity.lower(), 'medium')
    
    async def close(self):
        """Close the aiohttp session"""
        if self._session and not self._session.closed:
            await self._session.close()
```

### Plugin Registration

Update `backend/app/plugins/manager.py`:

```python
from .mde import MicrosoftDefenderForEndpointPlugin

class PluginManager:
    def __init__(self):
        self._plugins: Dict[str, EventSourcePlugin] = {}
        self._register_default_plugins()
    
    def _register_default_plugins(self):
        # ... existing plugins ...
        
        # Register Microsoft Defender for Endpoint plugin
        try:
            mde_plugin = MicrosoftDefenderForEndpointPlugin()
            self.register_plugin(mde_plugin)
            logger.info("Microsoft Defender for Endpoint plugin registered")
        except Exception as e:
            logger.warning(f"Failed to register MDE plugin: {e}")
```

## 🔗 Webhook Setup

### Create Webhook Endpoint

Create `backend/app/api/mde_webhook.py`:

```python
from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
import hmac
import hashlib
import json
import logging
from ..config_mde import mde_settings
from ..services.ingestion import ingestion_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/mde", tags=["mde-webhooks"])

def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """Verify webhook signature"""
    if not mde_settings.webhook_secret:
        return True  # Skip verification if no secret configured
    
    expected_signature = hmac.new(
        mde_settings.webhook_secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(f"sha256={expected_signature}", signature)

@router.post("/alerts")
async def handle_mde_alert_webhook(request: Request):
    """Handle MDE alert webhook"""
    try:
        # Get raw body for signature verification
        body = await request.body()
        
        # Verify signature if configured
        signature = request.headers.get('X-Signature', '')
        if not verify_webhook_signature(body, signature):
            logger.warning("Invalid webhook signature")
            raise HTTPException(status_code=401, detail="Invalid signature")
        
        # Parse webhook payload
        payload = json.loads(body.decode())
        
        # Process the alert
        await ingestion_service.process_mde_alerts([payload])
        
        logger.info("Processed MDE alert webhook")
        return {"status": "success", "message": "Alert processed"}
        
    except json.JSONDecodeError:
        logger.error("Invalid JSON in webhook payload")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        logger.error(f"Error processing MDE webhook: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/health")
async def webhook_health():
    """Webhook endpoint health check"""
    return {"status": "healthy", "endpoint": "mde-webhooks"}
```

### Configure Webhook in Azure

1. **Navigate to Defender for Endpoint settings**
   ```
   security.microsoft.com → Settings → General → Microsoft 365 Defender
   ```

2. **Configure webhook**
   - **Webhook URL**: `https://your-domain.com/webhooks/mde/alerts`
   - **Secret**: Generate a secure random secret
   - **Events**: Select relevant alert types

## 🧪 Testing Integration

### Test API Connection

Create test script `test_mde_connection.py`:

```python
import asyncio
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from app.plugins.mde import MicrosoftDefenderForEndpointPlugin

async def test_mde_connection():
    """Test MDE API connection"""
    plugin = MicrosoftDefenderForEndpointPlugin()
    
    try:
        # Test machine list
        machines = await plugin.get_machine_list()
        print(f"✅ Connected to MDE API")
        print(f"📊 Found {len(machines)} managed machines")
        
        # Test alerts
        alerts = await plugin.get_alerts()
        print(f"🚨 Found {len(alerts)} security alerts")
        
        # Test event parsing
        if alerts:
            sample_alert = alerts[0]
            unified_event = await plugin.parse_event(sample_alert)
            print(f"✅ Successfully parsed MDE alert: {unified_event.threat_name}")
        
        await plugin.close()
        return True
        
    except Exception as e:
        print(f"❌ MDE connection failed: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(test_mde_connection())
```

### Test Webhook Endpoint

```bash
# Test webhook endpoint
curl -X POST http://localhost:8000/webhooks/mde/alerts \
  -H "Content-Type: application/json" \
  -d '{"id": "test-alert", "title": "Test Alert", "severity": "high"}'
```

## 🔒 Security Considerations

### Production Security

1. **Use HTTPS in production**
2. **Store secrets in Azure Key Vault**
3. **Implement proper webhook validation**
4. **Use managed identities when possible**
5. **Regularly rotate client secrets**
6. **Implement rate limiting**
7. **Monitor API usage and quotas**

### Azure AD Application Security

1. **Use least privilege principles**
2. **Regularly review API permissions**
3. **Monitor application sign-in logs**
4. **Implement conditional access policies**
5. **Use certificate-based authentication for production**

## 📊 Monitoring and Troubleshooting

### Common Issues

1. **Authentication Failures**
   - Verify tenant ID, client ID, and client secret
   - Check API permissions and admin consent
   - Review Azure AD sign-in logs

2. **API Rate Limiting**
   - Implement exponential backoff
   - Monitor API usage thresholds
   - Consider batching requests

3. **Webhook Delivery Issues**
   - Verify webhook URL accessibility
   - Check firewall/proxy configurations
   - Monitor webhook delivery logs in Azure

### Logging Configuration

```python
import logging

# Configure logging for MDE integration
logging.getLogger('app.plugins.mde').setLevel(logging.INFO)
logging.getLogger('app.api.mde_webhook').setLevel(logging.INFO)
```

This integration guide provides a complete setup for connecting Epidigitalogy Modern to Microsoft Defender for Endpoint, including authentication, API integration, webhook handling, and security considerations.