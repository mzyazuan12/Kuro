"""
Canvas LMS Integration Routes
Provides endpoints for connecting to Canvas LMS, fetching courses, assignments, and calendar events.
Uses web scraping approach for data fetching (no API access token required).

Welcome email/SMS (when user saves notification settings with email/phone):
- Email: set SMTP_HOST, SMTP_FROM_EMAIL (or EMAIL_SMTP_HOST, EMAIL_FROM), and optionally
  SMTP_PORT (default 587), SMTP_USERNAME, SMTP_PASSWORD, SMTP_USE_TLS (default 1), SMTP_USE_SSL (0).
- SMS: set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER (or SMS_FROM_NUMBER).
"""

from flask import Blueprint, request, jsonify
import html as html_module
import os
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from threading import Thread
from typing import Any

import httpx

# Import the scraper service
from ..services.canvas_scraper import (
    initiate_browser_login_sync,
    scrape_courses_sync,
    scrape_assignments_sync,
    scrape_calendar_events_sync,
    scrape_calendar_events_range_sync,
    scrape_modules_sync,
    scrape_quizzes_sync,
    scrape_grades_sync,
    is_connected,
    delete_session,
    get_session_info,
    PLAYWRIGHT_AVAILABLE
)

canvas_bp = Blueprint("canvas", __name__)

# Notification settings storage
notification_settings_store = {}


def get_user_id():
    """Extract user ID from header."""
    user_id = request.headers.get("X-User-ID")
    if not user_id:
        return None
    return user_id


def _normalize_email_address(raw_email: str) -> str:
    email = (raw_email or "").strip()
    if "@" not in email:
        return ""
    return email


def _normalize_phone_number(raw_phone: str) -> str:
    raw = (raw_phone or "").strip()
    if not raw:
        return ""
    digits_only = "".join(ch for ch in raw if ch.isdigit())
    if not digits_only:
        return ""
    return f"+{digits_only}" if raw.startswith("+") else digits_only


def _format_reminder_windows(reminder_hours: Any) -> list[str]:
    normalized: list[int] = []
    if isinstance(reminder_hours, list):
        for hour in reminder_hours:
            try:
                value = int(hour)
            except (TypeError, ValueError):
                continue
            if value > 0:
                normalized.append(value)

    if not normalized:
        normalized = [24, 1]

    labels: list[str] = []
    for hour in sorted(set(normalized), reverse=True):
        if hour % 24 == 0:
            days = hour // 24
            labels.append(f"{days} day{'s' if days != 1 else ''}")
        else:
            labels.append(f"{hour} hour{'s' if hour != 1 else ''}")
    return labels


# Throttle: only send welcome again for the same channel after this many seconds.
WELCOME_THROTTLE_SECONDS = 24 * 60 * 60  # 24 hours


def _should_send_welcome_for_channel(
    settings: dict[str, Any],
    enabled_key: str,
    target_key: str,
    last_sent_key: str,
) -> bool:
    """True if channel is enabled, has a target address, and we haven't sent in the throttle window."""
    if not bool(settings.get(enabled_key)):
        return False
    target = (settings.get(target_key) or "").strip()
    if not target:
        return False
    last_sent = settings.get(last_sent_key)
    if not last_sent:
        return True
    try:
        sent_dt = datetime.fromisoformat(last_sent.replace("Z", "+00:00"))
        now = datetime.utcnow()
        if sent_dt.tzinfo:
            sent_dt = sent_dt.replace(tzinfo=None)
        return (now - sent_dt).total_seconds() >= WELCOME_THROTTLE_SECONDS
    except Exception:
        return True


def _build_welcome_email_body(reminder_labels: list[str]) -> str:
    reminder_summary = ", ".join(reminder_labels)
    return (
        "Hi there,\n\n"
        "Welcome to Kuro reminders. Your notification settings are active.\n\n"
        f"You will receive assignment reminders: {reminder_summary} before due time.\n\n"
        "If this was not you, open Schedule > Notification Settings and disable notifications.\n\n"
        "- Kuro"
    )


def _build_welcome_email_html(reminder_labels: list[str]) -> str:
    """Build a styled HTML welcome email (front-end quality, inline CSS for email clients)."""
    reminder_summary = ", ".join(reminder_labels)
    reminder_escaped = html_module.escape(reminder_summary)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Welcome to Kuro</title>
</head>
<body style="margin:0; padding:0; background-color:#0f0f0f; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; -webkit-font-smoothing: antialiased;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#0f0f0f; min-height:100vh;">
    <tr>
      <td align="center" style="padding: 32px 16px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width: 480px;">
          <tr>
            <td style="background-color: #1a1a1a; border-radius: 16px; border: 1px solid rgba(255,255,255,0.08); box-shadow: 0 24px 48px rgba(0,0,0,0.4); overflow: hidden;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                <tr>
                  <td style="padding: 32px 32px 24px; text-align: center; border-bottom: 1px solid rgba(255,255,255,0.06);">
                    <span style="font-size: 22px; font-weight: 700; letter-spacing: -0.02em; color: #ffffff;">Kuro</span>
                    <p style="margin: 8px 0 0; font-size: 13px; color: rgba(255,255,255,0.5); letter-spacing: 0.05em; text-transform: uppercase;">Notifications</p>
                  </td>
                </tr>
                <tr>
                  <td style="padding: 28px 32px 32px;">
                    <h1 style="margin: 0 0 16px; font-size: 20px; font-weight: 600; color: #ffffff; line-height: 1.35;">Hi there,</h1>
                    <p style="margin: 0 0 16px; font-size: 15px; line-height: 1.6; color: rgba(255,255,255,0.85);">
                      Welcome to Kuro reminders. Your notification settings are now active.
                    </p>
                    <div style="margin: 20px 0; padding: 16px; background: rgba(255,255,255,0.04); border-radius: 10px; border: 1px solid rgba(255,255,255,0.06);">
                      <p style="margin: 0 0 6px; font-size: 12px; color: rgba(255,255,255,0.5); text-transform: uppercase; letter-spacing: 0.04em;">Reminder schedule</p>
                      <p style="margin: 0; font-size: 15px; font-weight: 500; color: #e0e0e0;">{reminder_escaped} before due time</p>
                    </div>
                    <p style="margin: 0 0 24px; font-size: 14px; line-height: 1.6; color: rgba(255,255,255,0.65);">
                      If this wasn't you, open <strong style="color: rgba(255,255,255,0.9);">Schedule → Notification Settings</strong> and disable notifications.
                    </p>
                    <p style="margin: 0; font-size: 14px; color: rgba(255,255,255,0.5);">— Kuro</p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="padding: 20px 0 0; text-align: center;">
              <p style="margin: 0; font-size: 12px; color: rgba(255,255,255,0.35);">You're receiving this because you enabled email notifications.</p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def _build_welcome_sms_body(reminder_labels: list[str]) -> str:
    reminder_summary = ", ".join(reminder_labels)
    return (
        f"Welcome to Kuro. Notifications are active. "
        f"You will get assignment reminders {reminder_summary} before due time."
    )


def _send_welcome_email(email_address: str, reminder_labels: list[str]) -> bool:
    smtp_host = (
        os.getenv("SMTP_HOST")
        or os.getenv("EMAIL_SMTP_HOST")
        or ""
    ).strip()
    smtp_port_raw = (
        os.getenv("SMTP_PORT")
        or os.getenv("EMAIL_SMTP_PORT")
        or "587"
    ).strip()
    smtp_username = (
        os.getenv("SMTP_USERNAME")
        or os.getenv("EMAIL_SMTP_USERNAME")
        or ""
    ).strip()
    smtp_password = (
        os.getenv("SMTP_PASSWORD")
        or os.getenv("EMAIL_SMTP_PASSWORD")
        or ""
    ).strip()
    from_email = (
        os.getenv("SMTP_FROM_EMAIL")
        or os.getenv("EMAIL_FROM")
        or smtp_username
    ).strip()
    from_name = (os.getenv("SMTP_FROM_NAME") or "Kuro").strip()
    use_tls = (os.getenv("SMTP_USE_TLS", "1").strip().lower() in {"1", "true", "yes", "on"})
    use_ssl = (os.getenv("SMTP_USE_SSL", "0").strip().lower() in {"1", "true", "yes", "on"})

    if not smtp_host or not from_email:
        print("Skipping welcome email: SMTP is not configured (set SMTP_HOST and SMTP_FROM_EMAIL or EMAIL_SMTP_HOST).")
        return False

    try:
        smtp_port = int(smtp_port_raw)
    except ValueError:
        smtp_port = 587

    message = EmailMessage()
    message["Subject"] = "Welcome to Kuro notifications"
    message["From"] = f"{from_name} <{from_email}>"
    message["To"] = email_address
    message.set_content(_build_welcome_email_body(reminder_labels))
    message.add_alternative(_build_welcome_email_html(reminder_labels), subtype="html")

    try:
        if use_ssl:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(smtp_host, smtp_port, context=context, timeout=20) as server:
                if smtp_username and smtp_password:
                    server.login(smtp_username, smtp_password)
                server.send_message(message)
            print(f"Sent welcome email to {email_address}")
            return True

        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            if use_tls:
                context = ssl.create_default_context()
                server.starttls(context=context)
            if smtp_username and smtp_password:
                server.login(smtp_username, smtp_password)
            server.send_message(message)
        print(f"Sent welcome email to {email_address}")
        return True
    except Exception as err:
        print(f"Failed to send welcome email to {email_address}: {err}")
        return False


def _send_welcome_sms(phone_number: str, reminder_labels: list[str]) -> bool:
    twilio_account_sid = (os.getenv("TWILIO_ACCOUNT_SID") or "").strip()
    twilio_auth_token = (os.getenv("TWILIO_AUTH_TOKEN") or "").strip()
    twilio_from_number = (
        os.getenv("TWILIO_FROM_NUMBER")
        or os.getenv("SMS_FROM_NUMBER")
        or ""
    ).strip()

    if not twilio_account_sid or not twilio_auth_token or not twilio_from_number:
        print("Skipping welcome SMS: Twilio is not configured.")
        return False

    message_body = _build_welcome_sms_body(reminder_labels)
    twilio_url = f"https://api.twilio.com/2010-04-01/Accounts/{twilio_account_sid}/Messages.json"

    try:
        with httpx.Client(timeout=20) as client:
            response = client.post(
                twilio_url,
                data={
                    "From": twilio_from_number,
                    "To": phone_number,
                    "Body": message_body,
                },
                auth=(twilio_account_sid, twilio_auth_token),
            )
            response.raise_for_status()
        print(f"Sent welcome SMS to {phone_number}")
        return True
    except Exception as err:
        print(f"Failed to send welcome SMS to {phone_number}: {err}")
        return False


def send_welcome_notifications(
    user_id: str,
    settings: dict[str, Any],
    send_email: bool,
    send_sms: bool,
):
    reminder_labels = _format_reminder_windows(settings.get("reminderHours"))

    if send_email:
        email_address = (settings.get("emailAddress") or "").strip()
        if email_address:
            if _send_welcome_email(email_address, reminder_labels):
                if user_id in notification_settings_store:
                    notification_settings_store[user_id]["last_welcome_email_sent_at"] = datetime.utcnow().isoformat()
        else:
            print(f"Skipping welcome email for {user_id}: no email address provided.")

    if send_sms:
        phone_number = (settings.get("phoneNumber") or "").strip()
        if phone_number:
            if _send_welcome_sms(phone_number, reminder_labels):
                if user_id in notification_settings_store:
                    notification_settings_store[user_id]["last_welcome_sms_sent_at"] = datetime.utcnow().isoformat()
        else:
            print(f"Skipping welcome SMS for {user_id}: no phone number provided.")


@canvas_bp.route("/canvas/status", methods=["GET"])
def get_canvas_status():
    """Check if Canvas is connected for the current user."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    session_info = get_session_info(user_id)
    
    return jsonify({
        "connected": session_info is not None,
        "api_url": session_info.get("canvas_url") if session_info else None,
        "user_name": session_info.get("user_name") if session_info else None,
        "playwright_available": PLAYWRIGHT_AVAILABLE
    })


@canvas_bp.route("/canvas/connect", methods=["POST"])
def connect_canvas():
    """
    Connect to Canvas LMS via browser-based login.
    Opens a browser window for the user to log in and captures session cookies.
    """
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    if not PLAYWRIGHT_AVAILABLE:
        return jsonify({
            "error": "Playwright is not installed. Please install it with: pip install playwright && playwright install chromium"
        }), 500
    
    data = request.get_json()
    canvas_url = data.get("api_url", "").strip().rstrip("/")
    calendar_feed_url = data.get("calendar_feed_url", "").strip() or None
    
    if not canvas_url:
        return jsonify({"error": "Canvas URL is required"}), 400
    
    # Normalize URL - remove any existing protocol prefix first
    # Handle various malformed inputs like "https://", "https//", "http://", etc.
    import re
    canvas_url = re.sub(r'^https?:?/?/?', '', canvas_url)
    
    # Now add the proper protocol
    canvas_url = f"https://{canvas_url}"
    
    try:
        # Start browser login in a separate thread to not block
        # But we need to wait for it to complete for response
        success, message = initiate_browser_login_sync(user_id, canvas_url, calendar_feed_url)
        
        if success:
            session_info = get_session_info(user_id)
            return jsonify({
                "success": True,
                "message": message,
                "canvas_user": {
                    "name": session_info.get("user_name") if session_info else "Canvas User",
                }
            })
        else:
            return jsonify({"detail": message}), 400
            
    except Exception as e:
        return jsonify({"detail": f"Connection error: {str(e)}"}), 500


@canvas_bp.route("/canvas/calendar-feed", methods=["PUT"])
def update_calendar_feed():
    """
    Update the calendar feed URL for an existing Canvas connection.
    Users can copy this from Canvas: Calendar > Calendar Feed > copy the .ics URL
    """
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401

    if not is_connected(user_id):
        return jsonify({"error": "Canvas not connected"}), 400

    data = request.get_json() or {}
    feed_url = (data.get("calendar_feed_url") or data.get("feed_url") or "").strip()
    if not feed_url:
        return jsonify({"error": "calendar_feed_url is required"}), 400
    if "feeds/calendars" not in feed_url or ".ics" not in feed_url:
        return jsonify({"error": "Invalid calendar feed URL - should look like https://canvas.example.edu/feeds/calendars/user_XXX.ics"}), 400

    from ..services.canvas_scraper import load_session, save_session
    session = load_session(user_id)
    if not session:
        return jsonify({"error": "Session not found"}), 400

    session["calendar_feed_url"] = feed_url
    save_session(user_id, session)
    return jsonify({"success": True, "message": "Calendar feed URL updated"})


@canvas_bp.route("/canvas/disconnect", methods=["POST"])
def disconnect_canvas():
    """Disconnect from Canvas LMS."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    delete_session(user_id)
    
    if user_id in notification_settings_store:
        del notification_settings_store[user_id]
    
    return jsonify({"success": True, "message": "Disconnected from Canvas"})


@canvas_bp.route("/canvas/courses", methods=["GET"])
def get_courses():
    """Fetch all active courses from Canvas via scraping."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    if not is_connected(user_id):
        return jsonify({"error": "Canvas not connected", "courses": []}), 400
    
    courses, error = scrape_courses_sync(user_id)
    
    if error:
        return jsonify({"error": error, "courses": []}), 400
    
    return jsonify({
        "courses": [
            {
                "id": c.get("id"),
                "name": c.get("name"),
                "course_code": c.get("course_code", ""),
                "enrollment_term_id": None,
                "start_at": None,
                "end_at": None,
                "workflow_state": "available",
                "term": c.get("term", "")
            }
            for c in courses
        ]
    })


@canvas_bp.route("/canvas/assignments", methods=["GET"])
def get_assignments():
    """Fetch all upcoming assignments from Canvas via scraping."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    if not is_connected(user_id):
        return jsonify({"error": "Canvas not connected", "assignments": []}), 400
    
    assignments, error = scrape_assignments_sync(user_id)
    
    if error:
        return jsonify({"error": error, "assignments": []}), 400
    
    return jsonify({
        "assignments": [
            {
                "id": a.get("id"),
                "name": a.get("name"),
                "description": a.get("description", "")[:500],
                "due_at": a.get("due_at"),
                "points_possible": a.get("points_possible", 0),
                "course_id": a.get("course_id"),
                "course_name": a.get("course_name"),
                "submission_types": [],
                "has_submitted_submissions": a.get("submitted", False),
                "locked_for_user": False,
                "html_url": a.get("html_url", "")
            }
            for a in assignments
        ]
    })


@canvas_bp.route("/canvas/events", methods=["GET"])
def get_calendar_events():
    """Fetch calendar events from Canvas via scraping."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    if not is_connected(user_id):
        return jsonify({"error": "Canvas not connected", "events": []}), 400
    
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    if start_date or end_date:
        events, error = scrape_calendar_events_range_sync(user_id, start_date, end_date)
    else:
        events, error = scrape_calendar_events_sync(user_id)
    
    if error:
        return jsonify({"error": error, "events": []}), 400
    
    return jsonify({
        "events": [
            {
                "id": e.get("id"),
                "title": e.get("title"),
                "start_at": e.get("start_at"),
                "end_at": e.get("end_at"),
                "description": e.get("description", "")[:500],
                "location_name": e.get("location", ""),
                "context_code": e.get("context_code", ""),
                "course_id": e.get("course_id"),
                "workflow_state": "active",
                "html_url": e.get("html_url", "")
            }
            for e in events
        ]
    })


@canvas_bp.route("/canvas/grades", methods=["GET"])
def get_grades():
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401

    if not is_connected(user_id):
        return jsonify({"error": "Canvas not connected", "grades": []}), 400

    course_id = request.args.get("course_id")
    grades, error = scrape_grades_sync(user_id, course_id=course_id)
    if error:
        return jsonify({"error": error, "grades": []}), 400

    return jsonify({"grades": grades})


@canvas_bp.route("/canvas/modules", methods=["GET"])
def get_modules():
    """Fetch all modules from Canvas via scraping."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    if not is_connected(user_id):
        return jsonify({"error": "Canvas not connected", "modules": []}), 400
    
    course_id = request.args.get("course_id")
    modules, error = scrape_modules_sync(user_id, course_id)
    
    if error:
        return jsonify({"error": error, "modules": []}), 400
    
    return jsonify({
        "modules": [
            {
                "id": m.get("id"),
                "name": m.get("name"),
                "course_id": m.get("course_id"),
                "course_name": m.get("course_name"),
                "items": m.get("items", []),
                "html_url": m.get("html_url", "")
            }
            for m in modules
        ]
    })


@canvas_bp.route("/canvas/quizzes", methods=["GET"])
def get_quizzes():
    """Fetch all quizzes from Canvas via scraping."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    if not is_connected(user_id):
        return jsonify({"error": "Canvas not connected", "quizzes": []}), 400
    
    course_id = request.args.get("course_id")
    quizzes, error = scrape_quizzes_sync(user_id, course_id)
    
    if error:
        return jsonify({"error": error, "quizzes": []}), 400
    
    return jsonify({
        "quizzes": [
            {
                "id": q.get("id"),
                "name": q.get("name"),
                "course_id": q.get("course_id"),
                "course_name": q.get("course_name"),
                "due_at": q.get("due_at"),
                "points_possible": q.get("points_possible", 0),
                "quiz_type": q.get("quiz_type", ""),
                "html_url": q.get("html_url", "")
            }
            for q in quizzes
        ]
    })


@canvas_bp.route("/canvas/notifications", methods=["POST"])
def save_notification_settings():
    """Save notification preferences and schedule reminders."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    data = request.get_json() or {}
    previous_settings = notification_settings_store.get(user_id, {})

    next_settings = {
        "email": bool(data.get("email", False)),
        "emailAddress": _normalize_email_address(data.get("emailAddress", "")),
        "discord": bool(data.get("discord", False)),
        "discordWebhook": (data.get("discordWebhook", "") or "").strip(),
        "sms": bool(data.get("sms", False)),
        "phoneNumber": _normalize_phone_number(data.get("phoneNumber", "")),
        "reminderHours": data.get("reminderHours", [24, 1]),
        "updated_at": datetime.utcnow().isoformat(),
        "last_welcome_email_sent_at": previous_settings.get("last_welcome_email_sent_at"),
        "last_welcome_sms_sent_at": previous_settings.get("last_welcome_sms_sent_at"),
    }

    notification_settings_store[user_id] = next_settings

    # Send welcome whenever email/SMS is enabled with a valid address, throttle once per 24h per channel
    email_welcome_queued = _should_send_welcome_for_channel(
        next_settings, "email", "emailAddress", "last_welcome_email_sent_at"
    )
    sms_welcome_queued = _should_send_welcome_for_channel(
        next_settings, "sms", "phoneNumber", "last_welcome_sms_sent_at"
    )

    if email_welcome_queued or sms_welcome_queued:
        welcome_thread = Thread(
            target=send_welcome_notifications,
            args=(user_id, next_settings, email_welcome_queued, sms_welcome_queued),
            daemon=True,
        )
        welcome_thread.start()
    
    # Schedule background task to set up reminders
    if is_connected(user_id):
        thread = Thread(target=schedule_reminders, args=(user_id,), daemon=True)
        thread.start()
    
    return jsonify({
        "success": True,
        "message": "Notification settings saved",
        "welcomeQueued": {
            "email": email_welcome_queued,
            "sms": sms_welcome_queued,
        },
    })


@canvas_bp.route("/canvas/notifications", methods=["GET"])
def get_notification_settings():
    """Get current notification settings."""
    user_id = get_user_id()
    if not user_id:
        return jsonify({"error": "User ID required"}), 401
    
    settings = notification_settings_store.get(user_id, {
        "email": False,
        "emailAddress": "",
        "discord": False,
        "discordWebhook": "",
        "sms": False,
        "phoneNumber": "",
        "reminderHours": [24, 1]
    })
    
    return jsonify(settings)


def schedule_reminders(user_id: str):
    """
    Background task to schedule assignment reminders.
    In a production system, this would integrate with a task queue like Celery
    or a notification service.
    """
    if not is_connected(user_id) or user_id not in notification_settings_store:
        return
    
    settings = notification_settings_store[user_id]
    
    # For now, just log that reminders would be scheduled
    print(f"Would schedule reminders for user {user_id}:")
    print(f"  Email: {settings.get('email')} to {settings.get('emailAddress')}")
    print(f"  Discord: {settings.get('discord')} to {settings.get('discordWebhook')}")
    print(f"  SMS: {settings.get('sms')} to {settings.get('phoneNumber')}")
    print(f"  Reminder hours: {settings.get('reminderHours')}")


def send_discord_reminder(webhook_url: str, assignment_name: str, due_at: str, course_name: str):
    """Send a Discord webhook notification."""
    if not webhook_url:
        return

    try:
        with httpx.Client() as client:
            payload = {
                "embeds": [{
                    "title": "📚 Assignment Reminder",
                    "description": f"**{assignment_name}**\n{course_name}",
                    "color": 0x5865F2,
                    "fields": [
                        {"name": "Due", "value": due_at, "inline": True}
                    ],
                    "footer": {"text": "Canvas Assignment Reminder"}
                }]
            }
            
            client.post(webhook_url, json=payload)
    except Exception as e:
        print(f"Error sending Discord notification: {e}")
