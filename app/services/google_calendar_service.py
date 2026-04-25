"""
Google Calendar and Meet Service
Handles creation of calendar events with Google Meet links for interviews
"""

import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from ..config import settings


class GoogleCalendarService:
    """Service for managing Google Calendar events and Meet links"""
    
    SCOPES = [
        'https://www.googleapis.com/auth/calendar',
        'https://www.googleapis.com/auth/calendar.events'
    ]
    
    def __init__(self):
        self.credentials = None
        self.service = None
        self._initialize_service()
    
    def _load_token_from_file(self) -> Optional[Credentials]:
        """Load OAuth token from file"""
        token_file = settings.GOOGLE_CALENDAR_TOKEN_FILE
        if os.path.exists(token_file):
            try:
                with open(token_file, 'r') as f:
                    token_data = json.load(f)
                
                creds = Credentials(
                    token=token_data.get('token'),
                    refresh_token=token_data.get('refresh_token'),
                    token_uri=token_data.get('token_uri', 'https://oauth2.googleapis.com/token'),
                    client_id=settings.GOOGLE_CLIENT_ID,
                    client_secret=settings.GOOGLE_CLIENT_SECRET,
                    scopes=self.SCOPES
                )
                
                # Refresh if expired
                if creds and creds.expired and creds.refresh_token:
                    print("🔄 Refreshing Google Calendar token...")
                    creds.refresh(Request())
                    self._save_token_to_file(creds)
                    print("✅ Token refreshed successfully")
                
                return creds
            except Exception as e:
                print(f"⚠️ Failed to load token from file: {e}")
                return None
        return None
    
    def _save_token_to_file(self, creds: Credentials):
        """Save OAuth token to file"""
        token_file = settings.GOOGLE_CALENDAR_TOKEN_FILE
        try:
            token_data = {
                'token': creds.token,
                'refresh_token': creds.refresh_token,
                'token_uri': creds.token_uri,
                'client_id': creds.client_id,
                'client_secret': creds.client_secret,
                'scopes': creds.scopes
            }
            with open(token_file, 'w') as f:
                json.dump(token_data, f)
            print(f"💾 Token saved to {token_file}")
        except Exception as e:
            print(f"⚠️ Failed to save token to file: {e}")
    
    def _initialize_service(self):
        """Initialize Google Calendar API service with credentials"""
        try:
            # Try service account first (for server-to-server)
            if settings.GOOGLE_SERVICE_ACCOUNT_FILE and os.path.exists(settings.GOOGLE_SERVICE_ACCOUNT_FILE):
                self.credentials = service_account.Credentials.from_service_account_file(
                    settings.GOOGLE_SERVICE_ACCOUNT_FILE,
                    scopes=self.SCOPES
                )
                self.service = build('calendar', 'v3', credentials=self.credentials)
                print("✅ Google Calendar Service initialized with service account")
                return
            
            # Try OAuth credentials from file
            if settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET:
                creds = self._load_token_from_file()
                if creds and creds.valid:
                    self.credentials = creds
                    self.service = build('calendar', 'v3', credentials=self.credentials)
                    print("✅ Google Calendar Service initialized with OAuth credentials")
                    return
                else:
                    print("⚠️ No valid OAuth token found. Please authorize the application.")
                    print(f"   Visit: http://localhost:8000/api/v1/google-calendar/oauth/authorize")
                    self.service = None
            else:
                print("⚠️ No Google Calendar credentials configured")
                self.service = None
                
        except Exception as e:
            print(f"❌ Failed to initialize Google Calendar service: {str(e)}")
            self.service = None
    
    def is_enabled(self) -> bool:
        """Check if Google Meet integration is enabled and configured"""
        return settings.GOOGLE_MEET_ENABLED and self.service is not None
    
    def create_interview_event(
        self,
        candidate_email: str,
        candidate_name: str,
        interviewer_email: str,
        interview_type: str,
        offer_title: str,
        start_time: datetime,
        duration_minutes: int = 60,
        location: Optional[str] = None,
        additional_notes: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Create a calendar event with Google Meet link for an interview
        
        Args:
            candidate_email: Email of the candidate
            candidate_name: Full name of the candidate
            interviewer_email: Email of the interviewer
            interview_type: Type of interview (RH, Technique, Manager)
            offer_title: Title of the job offer
            start_time: Start time of the interview
            duration_minutes: Duration in minutes (default: 60)
            location: Physical location (optional)
            additional_notes: Additional notes for the event
            
        Returns:
            Dictionary with event details including meet_link, or None if failed
        """
        if not self.is_enabled():
            print("⚠️ Google Meet integration is disabled or not configured")
            return None
        
        try:
            # Calculate end time
            end_time = start_time + timedelta(minutes=duration_minutes)
            
            # Prepare event title
            interview_type_fr = {
                'rh': 'Entretien RH',
                'technique': 'Entretien Technique',
                'manager': 'Entretien Manager'
            }
            title = f"{interview_type_fr.get(interview_type, 'Entretien')} - {candidate_name} - {offer_title}"
            
            # Prepare description
            description_parts = [
                f"Type d'entretien: {interview_type_fr.get(interview_type, interview_type)}",
                f"Candidat: {candidate_name}",
                f"Poste: {offer_title}",
                f"Durée: {duration_minutes} minutes"
            ]
            
            if location:
                description_parts.append(f"Lieu: {location}")
            
            if additional_notes:
                description_parts.append(f"\nNotes:\n{additional_notes}")
            
            description = "\n".join(description_parts)
            
            # Prepare attendees
            attendees = [
                {'email': candidate_email, 'displayName': candidate_name},
                {'email': interviewer_email}
            ]
            
            # Create event body
            event_body = {
                'summary': title,
                'description': description,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'Africa/Tunis',  # Adjust based on your timezone
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'Africa/Tunis',
                },
                'attendees': attendees,
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 24 * 60},  # 1 day before
                        {'method': 'popup', 'minutes': 60},  # 1 hour before
                    ],
                },
                'conferenceData': {
                    'createRequest': {
                        'requestId': f"interview-{interview_type}-{start_time.timestamp()}",
                        'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                    }
                },
            }
            
            # Add location if provided
            if location:
                event_body['location'] = location
            
            # Create the event
            event = self.service.events().insert(
                calendarId=settings.GOOGLE_CALENDAR_ID,
                body=event_body,
                conferenceDataVersion=1,  # Required for Meet link
                sendUpdates='all'  # Send invitation emails to all attendees
            ).execute()
            
            # Extract Meet link
            meet_link = None
            if 'conferenceData' in event and 'entryPoints' in event['conferenceData']:
                for entry in event['conferenceData']['entryPoints']:
                    if entry['entryPointType'] == 'video':
                        meet_link = entry['uri']
                        break
            
            print(f"✅ Calendar event created successfully: {event.get('htmlLink')}")
            
            return {
                'event_id': event['id'],
                'event_link': event.get('htmlLink'),
                'meet_link': meet_link,
                'start_time': event['start']['dateTime'],
                'end_time': event['end']['dateTime'],
                'summary': event['summary']
            }
            
        except HttpError as e:
            print(f"❌ Google Calendar API error: {e}")
            return None
        except Exception as e:
            print(f"❌ Failed to create calendar event: {str(e)}")
            return None
    
    def update_interview_event(
        self,
        event_id: str,
        start_time: Optional[datetime] = None,
        duration_minutes: Optional[int] = None,
        location: Optional[str] = None,
        additional_notes: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Update an existing calendar event
        
        Args:
            event_id: Google Calendar event ID
            start_time: New start time (optional)
            duration_minutes: New duration (optional)
            location: New location (optional)
            additional_notes: Updated notes (optional)
            
        Returns:
            Dictionary with updated event details, or None if failed
        """
        if not self.is_enabled():
            return None
        
        try:
            # Get existing event
            event = self.service.events().get(
                calendarId=settings.GOOGLE_CALENDAR_ID,
                eventId=event_id
            ).execute()
            
            # Update fields
            if start_time:
                end_time = start_time + timedelta(minutes=duration_minutes or 60)
                event['start']['dateTime'] = start_time.isoformat()
                event['end']['dateTime'] = end_time.isoformat()
            
            if location:
                event['location'] = location
            
            if additional_notes:
                # Update description
                current_desc = event.get('description', '')
                event['description'] = f"{current_desc}\n\nMise à jour:\n{additional_notes}"
            
            # Update the event
            updated_event = self.service.events().update(
                calendarId=settings.GOOGLE_CALENDAR_ID,
                eventId=event_id,
                body=event,
                sendUpdates='all'  # Notify all attendees
            ).execute()
            
            print(f"✅ Calendar event updated successfully: {event_id}")
            
            return {
                'event_id': updated_event['id'],
                'event_link': updated_event.get('htmlLink'),
                'start_time': updated_event['start']['dateTime'],
                'end_time': updated_event['end']['dateTime']
            }
            
        except HttpError as e:
            print(f"❌ Google Calendar API error: {e}")
            return None
        except Exception as e:
            print(f"❌ Failed to update calendar event: {str(e)}")
            return None
    
    def cancel_interview_event(self, event_id: str) -> bool:
        """
        Cancel (delete) a calendar event
        
        Args:
            event_id: Google Calendar event ID
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_enabled():
            return False
        
        try:
            self.service.events().delete(
                calendarId=settings.GOOGLE_CALENDAR_ID,
                eventId=event_id,
                sendUpdates='all'  # Notify all attendees of cancellation
            ).execute()
            
            print(f"✅ Calendar event cancelled successfully: {event_id}")
            return True
            
        except HttpError as e:
            print(f"❌ Google Calendar API error: {e}")
            return False
        except Exception as e:
            print(f"❌ Failed to cancel calendar event: {str(e)}")
            return False


# Singleton instance
google_calendar_service = GoogleCalendarService()
