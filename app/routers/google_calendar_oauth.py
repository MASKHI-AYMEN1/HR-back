"""
Google Calendar OAuth Router
Handles OAuth flow for Google Calendar/Meet integration
"""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse, HTMLResponse
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
import json
import os

from app.config import settings
from app.services.google_calendar_service import google_calendar_service


router = APIRouter(prefix="/google-calendar/oauth", tags=["Google Calendar OAuth"])


def _get_flow():
    """Create OAuth flow"""
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth not configured")
    
    client_config = {
        "web": {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.GOOGLE_CALENDAR_REDIRECT_URI]
        }
    }
    
    flow = Flow.from_client_config(
        client_config,
        scopes=[
            'https://www.googleapis.com/auth/calendar',
            'https://www.googleapis.com/auth/calendar.events'
        ],
        redirect_uri=settings.GOOGLE_CALENDAR_REDIRECT_URI
    )
    
    return flow


@router.get("/authorize")
async def authorize():
    """
    Start OAuth flow to authorize Google Calendar access
    Admin should visit this URL to authorize the application
    """
    try:
        flow = _get_flow()
        authorization_url, state = flow.authorization_url(
            access_type='offline',  # Get refresh token
            include_granted_scopes='true',
            prompt='consent'  # Force consent to get refresh token
        )
        
        return RedirectResponse(url=authorization_url)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start OAuth flow: {str(e)}")


@router.get("/callback")
async def oauth_callback(request: Request):
    """
    OAuth callback endpoint
    Google redirects here after user authorizes the application
    """
    try:
        # Get authorization code from query params
        code = request.query_params.get('code')
        if not code:
            return HTMLResponse(
                content="""
                <html>
                    <head><title>Authorization Failed</title></head>
                    <body style="font-family: Arial, sans-serif; padding: 50px; text-align: center;">
                        <h1 style="color: #dc3545;">❌ Authorization Failed</h1>
                        <p>No authorization code received from Google.</p>
                        <p><a href="/api/v1/google-calendar/oauth/authorize">Try again</a></p>
                    </body>
                </html>
                """,
                status_code=400
            )
        
        # Exchange code for token
        flow = _get_flow()
        flow.fetch_token(code=code)
        
        credentials = flow.credentials
        
        # Save token to file
        token_data = {
            'token': credentials.token,
            'refresh_token': credentials.refresh_token,
            'token_uri': credentials.token_uri,
            'client_id': credentials.client_id,
            'client_secret': credentials.client_secret,
            'scopes': credentials.scopes
        }
        
        token_file = settings.GOOGLE_CALENDAR_TOKEN_FILE
        with open(token_file, 'w') as f:
            json.dump(token_data, f, indent=2)
        
        # Reinitialize the service with new credentials
        google_calendar_service._initialize_service()
        
        return HTMLResponse(
            content=f"""
            <html>
                <head>
                    <title>Authorization Successful</title>
                    <style>
                        body {{
                            font-family: Arial, sans-serif;
                            padding: 50px;
                            text-align: center;
                            background-color: #f8f9fa;
                        }}
                        .success-box {{
                            background: white;
                            padding: 40px;
                            border-radius: 10px;
                            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                            max-width: 600px;
                            margin: 0 auto;
                        }}
                        h1 {{ color: #28a745; }}
                        .token-info {{
                            background: #f8f9fa;
                            padding: 15px;
                            border-radius: 5px;
                            margin: 20px 0;
                            font-family: monospace;
                            font-size: 12px;
                            text-align: left;
                        }}
                        .btn {{
                            display: inline-block;
                            padding: 10px 20px;
                            background: #007bff;
                            color: white;
                            text-decoration: none;
                            border-radius: 5px;
                            margin-top: 20px;
                        }}
                    </style>
                </head>
                <body>
                    <div class="success-box">
                        <h1>✅ Authorization Successful!</h1>
                        <p>Google Calendar integration is now active.</p>
                        
                        <div class="token-info">
                            <strong>Token saved to:</strong> {token_file}<br>
                            <strong>Status:</strong> Active<br>
                            <strong>Features enabled:</strong>
                            <ul style="text-align: left; margin-top: 10px;">
                                <li>✅ Auto-create Google Meet links</li>
                                <li>✅ Send calendar invitations</li>
                                <li>✅ Sync interview schedules</li>
                            </ul>
                        </div>
                        
                        <p><strong>You can now close this window.</strong></p>
                        
                        <a href="{settings.FRONTEND_URL}" class="btn">Return to Application</a>
                    </div>
                </body>
            </html>
            """
        )
        
    except Exception as e:
        return HTMLResponse(
            content=f"""
            <html>
                <head><title>Authorization Error</title></head>
                <body style="font-family: Arial, sans-serif; padding: 50px; text-align: center;">
                    <h1 style="color: #dc3545;">❌ Authorization Error</h1>
                    <p>Failed to complete OAuth flow:</p>
                    <pre style="background: #f8f9fa; padding: 15px; border-radius: 5px;">{str(e)}</pre>
                    <p><a href="/api/v1/google-calendar/oauth/authorize">Try again</a></p>
                </body>
            </html>
            """,
            status_code=500
        )


@router.get("/status")
async def get_oauth_status():
    """
    Check Google Calendar OAuth status
    """
    is_enabled = google_calendar_service.is_enabled()
    
    token_file = settings.GOOGLE_CALENDAR_TOKEN_FILE
    has_token = os.path.exists(token_file)
    
    return {
        "enabled": is_enabled,
        "configured": bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET),
        "has_token": has_token,
        "token_file": token_file if has_token else None,
        "authorization_url": "/api/v1/google-calendar/oauth/authorize" if not is_enabled else None,
        "message": "Google Calendar integration is active" if is_enabled else "Please authorize the application to enable Google Meet integration"
    }


@router.post("/refresh")
async def refresh_service():
    """
    Manually refresh the Google Calendar service
    Useful after token updates
    """
    try:
        google_calendar_service._initialize_service()
        is_enabled = google_calendar_service.is_enabled()
        
        return {
            "success": True,
            "enabled": is_enabled,
            "message": "Service refreshed successfully" if is_enabled else "Service initialized but not ready (missing token)"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh service: {str(e)}")
