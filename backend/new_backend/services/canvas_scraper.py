"""
Canvas LMS Web Scraper Service
Uses Playwright to scrape data from Canvas when API access tokens are unavailable.
Supports browser-based login flow and session cookie extraction.
Scrapes courses, assignments, modules, and quizzes, returning metadata with links to Canvas pages.
No file downloading - only extracts displayable information and Canvas URLs.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from pathlib import Path
from urllib.parse import urlparse

import requests

try:
    from playwright.async_api import async_playwright, Browser, BrowserContext, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

# Storage for user sessions
user_sessions: Dict[str, Dict] = {}

# Session storage path
SESSION_DIR = Path(__file__).parent.parent / "cache" / "canvas_sessions"
SESSION_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class CanvasCourse:
    """Course data structure"""
    id: str
    name: str
    course_code: str
    term: str = ""
    

@dataclass
class CanvasAssignment:
    """Assignment data structure"""
    id: str
    name: str
    course_id: str
    course_name: str
    due_at: Optional[str] = None
    points_possible: float = 0
    description: str = ""
    html_url: str = ""
    submitted: bool = False


@dataclass
class CanvasCalendarEvent:
    """Calendar event data structure"""
    id: str
    title: str
    start_at: str
    end_at: Optional[str] = None
    description: str = ""
    location: str = ""
    html_url: str = ""
    context_code: str = ""
    course_id: Optional[str] = None


@dataclass
class CanvasModule:
    """Module data structure"""
    id: str
    name: str
    course_id: str
    course_name: str
    html_url: str = ""
    items: List[Dict] = None
    
    def __post_init__(self):
        if self.items is None:
            self.items = []


@dataclass
class CanvasQuiz:
    """Quiz data structure"""
    id: str
    name: str
    course_id: str
    course_name: str
    due_at: Optional[str] = None
    points_possible: float = 0
    html_url: str = ""
    quiz_type: str = ""


@dataclass
class CanvasSection:
    """Section data structure for organizing assignments/modules/quizzes"""
    name: str
    items: List[Dict] = None
    
    def __post_init__(self):
        if self.items is None:
            self.items = []


def get_session_path(user_id: str) -> Path:
    """Get path for storing user's browser session"""
    return SESSION_DIR / f"{user_id}_session.json"


def save_session(user_id: str, session_data: Dict):
    """Save user session to file"""
    session_path = get_session_path(user_id)
    with open(session_path, 'w') as f:
        json.dump(session_data, f)
    user_sessions[user_id] = session_data


def load_session(user_id: str) -> Optional[Dict]:
    """Load user session from file"""
    if user_id in user_sessions:
        return user_sessions[user_id]
    
    session_path = get_session_path(user_id)
    if session_path.exists():
        with open(session_path, 'r') as f:
            session_data = json.load(f)
            user_sessions[user_id] = session_data
            return session_data
    return None


def delete_session(user_id: str):
    """Delete user session"""
    if user_id in user_sessions:
        del user_sessions[user_id]
    
    session_path = get_session_path(user_id)
    if session_path.exists():
        session_path.unlink()


def is_connected(user_id: str) -> bool:
    """Check if user has an active Canvas session"""
    session = load_session(user_id)
    return session is not None and "canvas_url" in session


# Helper functions matching JavaScript helpers.js logic

def strip_invalid(string: str) -> str:
    """Sanitizes a string to be used as a filename"""
    if not string:
        return ""
    # Replace invalid characters with "-"
    invalid_chars = r'[/\\?%*:|"<>]'
    result = re.sub(invalid_chars, "-", string).strip()
    return result


def sanitize_text(string: str) -> str:
    """Sanitizes text for display (removes invalid filename characters but keeps text readable)"""
    if not string:
        return ""
    # Just clean up whitespace, keep the text as-is for display
    return string.strip()


async def get_sections(page: Page, section_selector: str, header_selector: str, 
                       item_selector: str) -> List[CanvasSection]:
    """Gets all sections from a page (returns metadata with Canvas links)"""
    sections_data = await page.evaluate(f"""
        (sectionSelector, headerSelector, itemSelector) => {{
            return Array.from(document.querySelectorAll(sectionSelector)).map(section => {{
                let name = section.querySelector(headerSelector)?.innerText || "";
                let links = Array.from(section.querySelectorAll(itemSelector))
                    .map(link => {{
                        let url = link.href;
                        let name = link.innerText || "";
                        let grade;
                        if (url.includes("/assignments/")) {{
                            try {{
                                grade = link.parentNode.querySelector(".score-display")?.innerText || "NA";
                            }} catch (e) {{
                                grade = "NA";
                            }}
                        }}
                        return {{ name, url, grade }};
                    }})
                    .filter(a => !a.url.includes("reviewee_id="));
                return {{ name, links }};
            }});
        }}
    """, section_selector, header_selector, item_selector)
    
    sections = []
    for section_data in sections_data:
        section_name = sanitize_text(section_data.get("name", ""))
        items = []
        for link in section_data.get("links", []):
            item_name = sanitize_text(link.get("name", ""))
            item_url = link.get("url", "")
            grade = sanitize_text(link.get("grade", "")) if link.get("grade") and link.get("grade") != "NA" else None
            
            items.append({
                "name": item_name,
                "url": item_url,
                "grade": grade
            })
        
        sections.append(CanvasSection(name=section_name, items=items))
    
    return sections


def print_log(type: str, name: str, message: str, indent: int = 0, additional: Any = None):
    """Prints a message to the console"""
    indent_str = "  " * indent
    print(f"[{type}]{indent_str} {name} | {message}")
    if additional:
        print(additional)


async def initiate_browser_login(user_id: str, canvas_url: str, calendar_feed_url: Optional[str] = None) -> Tuple[bool, str]:
    """
    Open a browser window for the user to log into Canvas.
    Captures session cookies after successful login.
    
    Returns: (success, message)
    """
    if not PLAYWRIGHT_AVAILABLE:
        return False, "Playwright is not installed. Run: pip install playwright && playwright install chromium"
    
    canvas_url = canvas_url.rstrip('/')
    
    try:
        async with async_playwright() as p:
            # Launch browser in headed mode so user can log in
            browser = await p.chromium.launch(
                headless=False,
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = await browser.new_context(
                viewport={'width': 1280, 'height': 800},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            
            page = await context.new_page()
            
            # Navigate to Canvas login
            await page.goto(f"{canvas_url}/login", wait_until='networkidle')
            
            # Wait for user to complete login (detect dashboard or courses page)
            print(f"[Canvas Scraper] Waiting for user to log in at {canvas_url}")
            
            try:
                # Wait for navigation to dashboard or any authenticated page
                await page.wait_for_url(
                    lambda url: '/courses' in url or '/dashboard' in url or '/?login_success' in url,
                    timeout=300000  # 5 minute timeout for login
                )
                
                # Give page time to fully load
                await asyncio.sleep(2)
                
                # Get user info from the page
                user_name = "Canvas User"
                try:
                    # Try to get user name from the global navigation
                    user_element = await page.query_selector('[class*="user_name"]')
                    if user_element:
                        user_name = await user_element.text_content()
                    else:
                        # Try profile button
                        profile_btn = await page.query_selector('[aria-label*="Profile"]')
                        if profile_btn:
                            user_name = await profile_btn.get_attribute('aria-label')
                except:
                    pass
                
                # Extract cookies
                cookies = await context.cookies()
                
                # Save session data
                session_data = {
                    "canvas_url": canvas_url,
                    "cookies": cookies,
                    "user_name": user_name.strip() if user_name else "Canvas User",
                    "connected_at": datetime.utcnow().isoformat(),
                    "last_sync": None
                }
                
                # Try to scrape calendar feed URL from calendar page
                try:
                    await page.goto(f"{canvas_url}/calendar", wait_until='domcontentloaded', timeout=15000)
                    await asyncio.sleep(2)
                    # Look for feed URL: link or input containing feeds/calendars
                    feed_url = await page.evaluate("""
                        () => {
                            const links = document.querySelectorAll('a[href*="feeds/calendars"]');
                            for (const a of links) {
                                const href = a.href || a.getAttribute('href');
                                if (href && href.includes('feeds/calendars') && href.endsWith('.ics')) return href;
                            }
                            const inputs = document.querySelectorAll('input[value*="feeds/calendars"]');
                            for (const i of inputs) {
                                if (i.value && i.value.includes('.ics')) return i.value;
                            }
                            const text = document.body.innerText || '';
                            const m = text.match(/https?:\\/\\/[^\\s]+feeds\\/calendars\\/user_[^\\s]+\\.ics/);
                            if (m) return m[0].trim();
                            return null;
                        }
                    """)
                    if feed_url:
                        session_data["calendar_feed_url"] = feed_url
                        print(f"[Canvas Scraper] Found calendar feed URL")
                except Exception as e:
                    print(f"[Canvas Scraper] Could not scrape calendar feed URL: {e}")

                # Use user-provided calendar feed URL if given (overrides scraped)
                if calendar_feed_url and calendar_feed_url.strip():
                    url = calendar_feed_url.strip()
                    if "feeds/calendars" in url and url.endswith(".ics"):
                        session_data["calendar_feed_url"] = url
                        print(f"[Canvas Scraper] Using user-provided calendar feed URL")

                save_session(user_id, session_data)
                
                await browser.close()
                
                return True, f"Successfully connected as {session_data['user_name']}"
                
            except asyncio.TimeoutError:
                await browser.close()
                return False, "Login timed out. Please try again."
                
    except Exception as e:
        return False, f"Browser error: {str(e)}"


def initiate_browser_login_sync(user_id: str, canvas_url: str, calendar_feed_url: Optional[str] = None) -> Tuple[bool, str]:
    """Synchronous wrapper for browser login"""
    return asyncio.run(initiate_browser_login(user_id, canvas_url, calendar_feed_url))


async def scrape_courses(user_id: str) -> Tuple[List[CanvasCourse], Optional[str]]:
    """Scrape courses from Canvas"""
    session = load_session(user_id)
    if not session:
        print("[Canvas Scraper] No session found for user")
        return [], "Not connected to Canvas"
    
    if not PLAYWRIGHT_AVAILABLE:
        return [], "Playwright not available"
    
    canvas_url = session["canvas_url"]
    cookies = session["cookies"]
    
    print(f"[Canvas Scraper] Starting course scrape for {canvas_url}")
    
    courses = []
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            
            # Set cookies
            await context.add_cookies(cookies)
            
            page = await context.new_page()
            
            # Navigate to courses page
            print(f"[Canvas Scraper] Navigating to {canvas_url}/courses")
            try:
                response = await page.goto(f"{canvas_url}/courses", wait_until='domcontentloaded', timeout=45000)
                # Wait a bit for dynamic content
                await asyncio.sleep(2)
            except asyncio.TimeoutError:
                print("[Canvas Scraper] Timeout loading courses page, trying 'load'...")
                try:
                    response = await page.goto(f"{canvas_url}/courses", wait_until='load', timeout=45000)
                    await asyncio.sleep(2)
                except asyncio.TimeoutError:
                    await browser.close()
                    return [], "Timeout loading Canvas courses page. Please try again."
            
            # Check if we got redirected to login
            current_url = page.url
            print(f"[Canvas Scraper] Current URL after navigation: {current_url}")
            
            if '/login' in current_url or 'login.' in current_url or 'unauthorized' in current_url.lower():
                await browser.close()
                # Clear invalid session
                delete_session(user_id)
                return [], "Session expired. Please reconnect to Canvas."
            
            # Get page HTML for debugging
            page_content = await page.content()
            print(f"[Canvas Scraper] Page content length: {len(page_content)}")
            
            # Try multiple selectors for course cards (Canvas UI varies)
            selectors_to_try = [
                '[class*="ic-DashboardCard"]',           # Classic Canvas dashboard
                '.ic-DashboardCard',                      # Exact class
                '[data-testid="dashboard-card"]',         # New Canvas UI
                '.course-card',                            # Alternative selector
                '.course-list-item',                       # List view
                'a[href*="/courses/"][class*="course"]',  # Course links
            ]
            
            course_cards = []
            used_selector = None
            
            for selector in selectors_to_try:
                try:
                    await page.wait_for_selector(selector, timeout=3000)
                    course_cards = await page.query_selector_all(selector)
                    if course_cards:
                        used_selector = selector
                        print(f"[Canvas Scraper] Found {len(course_cards)} elements with selector: {selector}")
                        break
                except:
                    continue
            
            if not course_cards:
                print("[Canvas Scraper] No course cards found with standard selectors, trying fallback...")
                # Fallback: Look for any links to courses
                course_links = await page.query_selector_all('a[href*="/courses/"]')
                print(f"[Canvas Scraper] Found {len(course_links)} course links")
                
                seen_ids = set()
                for link in course_links:
                    try:
                        # Extract course ID and Name
                        href = await link.get_attribute('href')
                        if not href or '/courses/' not in href:
                            continue
                        
                        course_id = href.split('/courses/')[1].split('/')[0]
                        
                        name = await link.text_content()
                        name = name.strip() if name else f"Course {course_id}"
                        
                        # --- NEW FILTERING LOGIC ---
                        # Only keep courses that match current terms or special categories
                        # Adjust these strings if your semester naming changes
                        target_terms = ["26 SPRING", "Spring 2026", "Ongoing", "Advising", "Hub"]
                        
                        is_relevant = any(term in name for term in target_terms)
                        
                        if not is_relevant:
                            # Skip old courses like "24 FALL" or "25 FALL"
                            continue
                        # ---------------------------

                        # Deduplicate
                        if course_id in seen_ids or any(c.id == course_id for c in courses):
                            continue
                        seen_ids.add(course_id)
                        
                        # Get course code (e.g., CSCE 221)
                        code_match = re.search(r'([A-Z]{3,4}\s+\d{3})', name)
                        course_code = code_match.group(1) if code_match else name[:10]
                        
                        courses.append(CanvasCourse(
                            id=course_id,
                            name=name,
                            course_code=course_code,
                            term="26 SPRING" # You can dynamically parse this if needed
                        ))
                        print(f"[Canvas Scraper] Found course: {name} (ID: {course_id})")
                    except Exception as e:
                        print(f"[Canvas Scraper] Error parsing course link: {e}")
                        continue
            else:
                # Parse course cards with the found selector
                for card in course_cards:
                    try:
                        # Get course link and extract ID
                        link = await card.query_selector('a[href*="/courses/"]')
                        if not link:
                            # The card itself might be the link
                            href = await card.get_attribute('href')
                            if not href:
                                continue
                        else:
                            href = await link.get_attribute('href')
                        
                        course_id_match = re.search(r'/courses/(\d+)', href)
                        if not course_id_match:
                            continue
                        
                        course_id = course_id_match.group(1)
                        
                        # Try multiple selectors for course name
                        name = None
                        name_selectors = [
                            '[class*="ic-DashboardCard__header-title"]',
                            '[class*="header-title"]',
                            '[class*="course-title"]',
                            '.course-name',
                            'h2', 'h3', 'h4',
                            '[aria-label]'
                        ]
                        
                        for name_sel in name_selectors:
                            title_el = await card.query_selector(name_sel)
                            if title_el:
                                name = await title_el.text_content()
                                if name and name.strip():
                                    name = name.strip()
                                    break
                        
                        if not name:
                            name = f"Course {course_id}"
                        
                        # Get course code
                        code_el = await card.query_selector('[class*="ic-DashboardCard__header-subtitle"]')
                        course_code = await code_el.text_content() if code_el else ""
                        
                        # Get term if available
                        term_el = await card.query_selector('[class*="ic-DashboardCard__header-term"]')
                        term = await term_el.text_content() if term_el else ""
                        
                        # --- NEW FILTERING LOGIC ---
                        # Only keep courses that match current terms or special categories
                        target_terms = ["26 SPRING", "Spring 2026", "Ongoing", "Advising", "Hub"]
                        
                        is_relevant = any(term in name for term in target_terms)
                        
                        if not is_relevant:
                            # Skip old courses like "24 FALL" or "25 FALL"
                            print(f"[Canvas Scraper] Skipping old course: {name}")
                            continue
                        # ---------------------------
                        
                        courses.append(CanvasCourse(
                            id=course_id,
                            name=name,
                            course_code=course_code.strip() if course_code else "",
                            term=term.strip() if term else ""
                        ))
                        print(f"[Canvas Scraper] Found course: {name} (ID: {course_id})")
                    except Exception as e:
                        print(f"[Canvas Scraper] Error parsing course card: {e}")
                        continue
            
            # Also try to get courses from the sidebar as last resort
            if not courses:
                print("[Canvas Scraper] Trying sidebar navigation...")
                sidebar_links = await page.query_selector_all('nav a[href*="/courses/"]')
                for link in sidebar_links:
                    try:
                        href = await link.get_attribute('href')
                        course_id_match = re.search(r'/courses/(\d+)', href)
                        if not course_id_match:
                            continue
                        
                        course_id = course_id_match.group(1)
                        name = await link.text_content()
                        name_stripped = name.strip() if name else f"Course {course_id}"
                        
                        # --- NEW FILTERING LOGIC ---
                        # Only keep courses that match current terms or special categories
                        target_terms = ["26 SPRING", "Spring 2026", "Ongoing", "Advising", "Hub"]
                        
                        is_relevant = any(term in name_stripped for term in target_terms)
                        
                        if not is_relevant:
                            # Skip old courses like "24 FALL" or "25 FALL"
                            print(f"[Canvas Scraper] Skipping old course: {name_stripped}")
                            continue
                        # ---------------------------
                        
                        # Get course code
                        code_match = re.search(r'([A-Z]{3,4}\s+\d{3})', name_stripped)
                        course_code = code_match.group(1) if code_match else name_stripped[:10]
                        
                        courses.append(CanvasCourse(
                            id=course_id,
                            name=name_stripped,
                            course_code=course_code,
                            term="26 SPRING"
                        ))
                    except:
                        continue
            
            await browser.close()
            
            print(f"[Canvas Scraper] Total courses found: {len(courses)}")
            
            if not courses:
                return [], "No courses found. The page may have a different layout."
            
            return courses, None
            
    except asyncio.TimeoutError as e:
        print(f"[Canvas Scraper] Timeout error: {e}")
        return [], f"Timeout loading courses page. Please try again."
    except Exception as e:
        print(f"[Canvas Scraper] Error scraping courses: {e}")
        import traceback
        traceback.print_exc()
        return [], f"Error scraping courses: {str(e)}"


async def scrape_assignments(user_id: str) -> Tuple[List[CanvasAssignment], Optional[str]]:
    """Scrape assignments from Canvas"""
    session = load_session(user_id)
    if not session:
        return [], "Not connected to Canvas"
    
    canvas_url = session["canvas_url"]
    cookies = session["cookies"]
    
    print(f"[Canvas Scraper] Starting assignment scrape for {canvas_url}")
    
    assignments = []

    try:
        courses, err = await scrape_courses(user_id)
        if err:
            return [], err

        course_map = {c.id: c for c in courses}

        def _fetch_all_course_assignments() -> Tuple[List[CanvasAssignment], Optional[str]]:
            req = _build_requests_session(canvas_url, cookies)
            all_items: List[CanvasAssignment] = []
            for course in courses:
                items, api_err = _fetch_course_assignments_api(req, canvas_url, course.id)
                if api_err:
                    return [], api_err
                for a in items:
                    a.course_name = course_map.get(a.course_id, course).name
                all_items.extend(items)
            return all_items, None

        api_assignments, api_error = await asyncio.to_thread(_fetch_all_course_assignments)
        if api_error is None and api_assignments is not None:
            api_assignments.sort(key=lambda x: x.due_at or "9999")
            return api_assignments, None
    except Exception as e:
        print(f"[Canvas Scraper] API assignment fetch failed, falling back to Playwright: {e}")
    
    try:
        if not PLAYWRIGHT_AVAILABLE:
            return [], "Playwright not available"

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            # Set cookies
            await context.add_cookies(cookies)
            
            page = await context.new_page()
            
            # First get courses
            print("[Canvas Scraper] Fetching courses for assignment scraping...")
            courses, err = await scrape_courses(user_id)
            if err:
                print(f"[Canvas Scraper] Failed to get courses: {err}")
                await browser.close()
                return [], err
            
            print(f"[Canvas Scraper] Found {len(courses)} courses to scrape assignments from")
            
            # For each course, get assignments
            for course in courses:
                course_page = None
                try:
                    print(f"[Canvas Scraper] Scraping assignments for course: {course.name} ({course.id})")
                    url = f"{canvas_url}/courses/{course.id}/assignments"
                    
                    # Create a new page for each course to avoid state issues
                    course_page = await context.new_page()
                    
                    # Use 'domcontentloaded' instead of 'networkidle' - more reliable for Canvas
                    # Increase timeout to 45 seconds
                    try:
                        await course_page.goto(url, wait_until='domcontentloaded', timeout=45000)
                    except asyncio.TimeoutError:
                        print(f"[Canvas Scraper] Timeout loading page for course {course.id}, trying with 'load'...")
                        try:
                            await course_page.goto(url, wait_until='load', timeout=45000)
                        except asyncio.TimeoutError:
                            print(f"[Canvas Scraper] Timeout loading assignments page for course {course.id}")
                            await course_page.close()
                            continue
                    
                    # Wait a bit for dynamic content
                    await asyncio.sleep(2)
                    
                    # Check if redirected to login
                    current_url = course_page.url
                    if '/login' in current_url or 'login.' in current_url or 'unauthorized' in current_url.lower():
                        print(f"[Canvas Scraper] Session expired or unauthorized for course {course.id}")
                        await course_page.close()
                        # Don't delete session here - let user know on frontend
                        continue
                    
                    # Wait for any assignment-related element to appear
                    # Try waiting for common Canvas elements
                    try:
                        await course_page.wait_for_selector(
                            '.assignment_group, .ig-list, .assignment, [class*="assignment"], #assignments',
                            timeout=5000
                        )
                    except:
                        # If no assignments container found, might be empty page
                        pass
                    
                    # Try to find assignment list
                    found_assignments = False
                    
                    # Try multiple selectors for assignment list
                    selectors = [
                        '.assignment_group .assignment',     # Standard
                        '.ig-list .ig-row',                  # Item groups
                        '.assignment',                       # Generic class
                        'li.assignment',                     # List item
                        '[class*="assignment"]',             # wildcard
                        '.student-assignment-list .assignment-list-item', # Student view
                        'a[href*="/assignments/"]'           # Direct assignment links
                    ]
                    
                    assignment_elements = []
                    for selector in selectors:
                        try:
                            elements = await course_page.query_selector_all(selector)
                            if elements:
                                # Filter to only include actual assignment items (not headers, etc.)
                                valid_elements = []
                                for el in elements:
                                    # Check if element has a link to an assignment
                                    link = await el.query_selector('a[href*="/assignments/"]')
                                    if link or (await el.evaluate('el => el.tagName') == 'A' and '/assignments/' in (await el.get_attribute('href') or '')):
                                        valid_elements.append(el)
                                
                                if valid_elements:
                                    assignment_elements = valid_elements
                                    print(f"[Canvas Scraper] Found {len(assignment_elements)} assignments with selector: {selector}")
                                    found_assignments = True
                                    break
                        except Exception as e:
                            continue
                    
                    if not found_assignments:
                        # Check if page has a "No assignments" message or is actually empty
                        try:
                            page_text = await course_page.evaluate('() => document.body.innerText')
                            if 'no assignments' in page_text.lower() or 'assignments have been created' in page_text.lower():
                                print(f"[Canvas Scraper] Course {course.id} has no assignments")
                            else:
                                print(f"[Canvas Scraper] Could not find assignments for course {course.id} - page structure may be different")
                        except:
                            pass
                        await course_page.close()
                        continue
                    
                    for elem in assignment_elements:
                        try:
                            # Get assignment link and ID
                            link = await elem.query_selector('a.ig-title')
                            
                            if not link:
                                # Try other link selectors
                                link = await elem.query_selector('a[href*="/assignments/"]')
                            
                            if not link:
                                # Try the element itself if it's a link
                                tag = await elem.evaluate('el => el.tagName')
                                if tag == 'A':
                                    link = elem
                            
                            if not link:
                                continue
                            
                            href = await link.get_attribute('href')
                            if not href:
                                continue
                                
                            assignment_id_match = re.search(r'/assignments/(\d+)', href)
                            if not assignment_id_match:
                                continue
                            
                            assignment_id = assignment_id_match.group(1)
                            
                            name = await link.text_content()
                            
                            # Get due date
                            due_at = None
                            try:
                                # Try standard due date location
                                due_el = await elem.query_selector('.assignment-date-due')
                                if not due_el:
                                    due_el = await elem.query_selector('.due-date')
                                
                                if due_el:
                                    due_text = await due_el.text_content()
                                    due_at = parse_due_date(due_text)
                            except:
                                pass
                            
                            # Get points
                            points = 0
                            try:
                                points_el = await elem.query_selector('.points_possible')
                                if not points_el:
                                    points_el = await elem.query_selector('.score-display')
                                
                                if points_el:
                                    points_text = await points_el.text_content()
                                    points = extract_points(points_text)
                            except:
                                pass
                            
                            # Check if submitted
                            submitted = False
                            try:
                                submitted_el = await elem.query_selector('[class*="submitted"]')
                                if not submitted_el:
                                    # check icon
                                    submitted_el = await elem.query_selector('.icon-check')
                                submitted = submitted_el is not None
                            except:
                                pass
                            
                            assignments.append(CanvasAssignment(
                                id=assignment_id,
                                name=name.strip() if name else f"Assignment {assignment_id}",
                                course_id=course.id,
                                course_name=course.name,
                                due_at=due_at,
                                points_possible=points,
                                html_url=f"{canvas_url}{href}" if href.startswith('/') else href,
                                submitted=submitted
                            ))
                        except Exception as e:
                            print(f"[Canvas Scraper] Error parsing assignment: {e}")
                            import traceback
                            traceback.print_exc()
                            continue
                    
                    # Close the course page
                    await course_page.close()
                    course_page = None
                            
                except asyncio.TimeoutError:
                    print(f"[Canvas Scraper] Timeout loading assignments for course {course.id}")
                    if course_page:
                        await course_page.close()
                    continue
                except Exception as e:
                    print(f"[Canvas Scraper] Error loading course {course.id} assignments: {e}")
                    import traceback
                    traceback.print_exc()
                    if course_page:
                        await course_page.close()
                    continue
            
            await browser.close()
            
            print(f"[Canvas Scraper] Total assignments found: {len(assignments)}")
            
            # Sort by due date
            assignments.sort(key=lambda x: x.due_at or "9999")
            
            return assignments, None
            
    except Exception as e:
        print(f"[Canvas Scraper] General error scraping assignments: {e}")
        import traceback
        traceback.print_exc()
        return [], f"Error scraping assignments: {str(e)}"


def _parse_ics_content(ics_content: str, canvas_url: str) -> List[CanvasCalendarEvent]:
    """
    Parse ICS (iCalendar) content and return CanvasCalendarEvent list.
    Handles both DATE (20260116) and DATETIME (20260123T004500Z) formats.
    """
    events: List[CanvasCalendarEvent] = []
    if not ics_content or "BEGIN:VCALENDAR" not in ics_content:
        return events

    # Split into VEVENT blocks
    vevent_blocks = re.split(r"BEGIN:VEVENT\s*\n", ics_content, flags=re.IGNORECASE)
    for block in vevent_blocks[1:]:  # Skip before first BEGIN:VEVENT
        end_idx = block.find("END:VEVENT")
        if end_idx >= 0:
            block = block[:end_idx]

        lines = block.split("\n")
        props: Dict[str, str] = {}
        for line in lines:
            # Handle line folding (lines starting with space/tab continue previous)
            if line.startswith(" ") or line.startswith("\t"):
                if props:
                    last_key = list(props.keys())[-1]
                    props[last_key] = (props.get(last_key) or "") + line.strip()
                continue
            if ":" in line:
                key, _, val = line.partition(":")
                # Normalize key (strip params like ;VALUE=DATE)
                key_base = key.split(";")[0].strip().upper()
                if key_base in ("DTSTART", "DTEND", "SUMMARY", "UID", "URL", "DESCRIPTION"):
                    props[key_base] = val.strip().replace("\\,", ",")

        uid = props.get("UID", "")
        summary = sanitize_text(props.get("SUMMARY", ""))
        if not summary:
            summary = f"Event {uid}" if uid else f"Event {len(events)}"

        # Parse DTSTART
        dtstart_raw = props.get("DTSTART", "")
        start_at = ""
        if dtstart_raw:
            # DATE: 20260116
            if "T" in dtstart_raw:
                # 20260123T004500Z -> ISO
                start_at = f"{dtstart_raw[:4]}-{dtstart_raw[4:6]}-{dtstart_raw[6:8]}T{dtstart_raw[9:11]}:{dtstart_raw[11:13]}:{dtstart_raw[13:15]}Z"
            else:
                start_at = f"{dtstart_raw[:4]}-{dtstart_raw[4:6]}-{dtstart_raw[6:8]}T00:00:00Z"

        # Parse DTEND
        dtend_raw = props.get("DTEND", "")
        end_at: Optional[str] = None
        if dtend_raw:
            if "T" in dtend_raw:
                end_at = f"{dtend_raw[:4]}-{dtend_raw[4:6]}-{dtend_raw[6:8]}T{dtend_raw[9:11]}:{dtend_raw[11:13]}:{dtend_raw[13:15]}Z"
            else:
                end_at = f"{dtend_raw[:4]}-{dtend_raw[4:6]}-{dtend_raw[6:8]}T23:59:59Z"

        # Extract course_id from SUMMARY like "[CSCE-221:200,500,...]" or URL
        html_url = props.get("URL", "")
        course_id: Optional[str] = None
        if html_url and "include_contexts=course_" in html_url:
            m = re.search(r"course_(\d+)", html_url)
            if m:
                course_id = m.group(1)
        if not course_id and "[" in summary and "]" in summary:
            m = re.search(r"\[([^\]]+)\]", summary)
            if m and re.search(r"\d{3,}", m.group(1)):
                # e.g. "CSCE-221:200,500" - we don't have course_id from summary, leave None
                pass

        context_code = f"course_{course_id}" if course_id else ""

        events.append(CanvasCalendarEvent(
            id=uid or f"ics-{len(events)}",
            title=summary,
            start_at=start_at,
            end_at=end_at,
            description=sanitize_text(props.get("DESCRIPTION", "") or "")[:500],
            location="",
            html_url=html_url or "",
            context_code=context_code,
            course_id=course_id,
        ))

    return events


def _get_calendar_feed_url(session: Dict, canvas_url: str) -> Optional[str]:
    """Get calendar feed URL from session (stored when scraped or provided by user)."""
    return session.get("calendar_feed_url")


def _build_requests_session(canvas_url: str, cookies: List[Dict]) -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
    })

    parsed = urlparse(canvas_url)
    host = parsed.hostname or ""

    jar = requests.cookies.RequestsCookieJar()
    for c in cookies or []:
        name = c.get("name")
        value = c.get("value")
        if not name or value is None:
            continue
        domain = c.get("domain") or host
        path = c.get("path") or "/"
        try:
            jar.set(name, value, domain=domain, path=path)
        except Exception:
            try:
                jar.set(name, value)
            except Exception:
                pass
    s.cookies = jar
    return s


def _parse_next_link(link_header: str) -> Optional[str]:
    if not link_header:
        return None
    parts = [p.strip() for p in link_header.split(",")]
    for part in parts:
        if 'rel="next"' not in part:
            continue
        m = re.search(r'<([^>]+)>', part)
        if m:
            return m.group(1)
    return None


def _canvas_api_get_all(session: requests.Session, url: str, params: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    items: List[Dict[str, Any]] = []
    next_url: Optional[str] = url
    next_params: Optional[Dict[str, Any]] = params
    page_count = 0

    while next_url:
        page_count += 1
        if page_count > 50:
            return items, "Canvas API pagination limit reached"

        try:
            resp = session.get(next_url, params=next_params, timeout=30)
        except Exception as e:
            return items, f"Canvas API request failed: {e}"

        if resp.status_code in (401, 403):
            return items, "Session expired. Please reconnect to Canvas."
        if not resp.ok:
            return items, f"Canvas API error {resp.status_code}"

        try:
            data = resp.json()
        except Exception:
            return items, "Canvas API returned non-JSON response"

        if isinstance(data, list):
            items.extend(data)
        else:
            return items, "Canvas API returned unexpected shape"

        link_header = resp.headers.get("Link") or resp.headers.get("link") or ""
        next_url = _parse_next_link(link_header)
        next_params = None

    return items, None


def _fetch_course_assignments_api(session: requests.Session, canvas_url: str, course_id: str) -> Tuple[List[CanvasAssignment], Optional[str]]:
    url = f"{canvas_url}/api/v1/courses/{course_id}/assignments"
    params = {
        "per_page": 100,
        "include[]": ["submission"],
    }
    data, err = _canvas_api_get_all(session, url, params)
    if err:
        return [], err

    items: List[CanvasAssignment] = []
    for a in data:
        try:
            assignment_id = str(a.get("id") or "")
            if not assignment_id:
                continue
            name = sanitize_text(a.get("name") or f"Assignment {assignment_id}")
            due_at = a.get("due_at")
            points_possible = float(a.get("points_possible") or 0)
            html_url = a.get("html_url") or ""
            submission = a.get("submission") or {}
            submitted = bool(submission.get("submitted_at")) if isinstance(submission, dict) else False
            items.append(CanvasAssignment(
                id=assignment_id,
                name=name,
                course_id=str(course_id),
                course_name="",
                due_at=due_at,
                points_possible=points_possible,
                description="",
                html_url=html_url,
                submitted=submitted,
            ))
        except Exception:
            continue

    return items, None


def _fetch_ics_calendar_events(canvas_url: str, cookies: List[Dict], feed_url: str) -> Tuple[List[CanvasCalendarEvent], Optional[str]]:
    """Fetch and parse ICS calendar feed. Feed URL can be relative to canvas_url or absolute."""
    try:
        if feed_url.startswith("/"):
            feed_url = f"{canvas_url.rstrip('/')}{feed_url}"
        elif not feed_url.startswith("http"):
            feed_url = f"{canvas_url.rstrip('/')}/feeds/calendars/{feed_url}" if "/feeds/" not in feed_url else f"{canvas_url.rstrip('/')}/{feed_url.lstrip('/')}"

        req = _build_requests_session(canvas_url, cookies)
        resp = req.get(feed_url, timeout=30)
        if resp.status_code != 200:
            return [], f"ICS feed returned {resp.status_code}"

        ics_content = resp.text
        events = _parse_ics_content(ics_content, canvas_url)
        return events, None
    except Exception as e:
        return [], str(e)


async def _scrape_calendar_feed_url_playwright(canvas_url: str, cookies: List[Dict]) -> Optional[str]:
    """Use Playwright to scrape the calendar feed URL from the Canvas calendar page."""
    if not PLAYWRIGHT_AVAILABLE:
        return None
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            await context.add_cookies(cookies)
            page = await context.new_page()
            await page.goto(f"{canvas_url}/calendar", wait_until='domcontentloaded', timeout=20000)
            await asyncio.sleep(2)
            feed_url = await page.evaluate("""
                () => {
                    const links = document.querySelectorAll('a[href*="feeds/calendars"]');
                    for (const a of links) {
                        const href = a.href || a.getAttribute('href');
                        if (href && href.includes('feeds/calendars') && href.includes('.ics')) return href;
                    }
                    const inputs = document.querySelectorAll('input[value*="feeds/calendars"]');
                    for (const i of inputs) {
                        if (i.value && i.value.includes('.ics')) return i.value;
                    }
                    return null;
                }
            """)
            await browser.close()
            return feed_url
    except Exception as e:
        print(f"[Canvas Scraper] Playwright calendar feed scrape failed: {e}")
        return None


async def scrape_calendar_events(user_id: str, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Tuple[List[CanvasCalendarEvent], Optional[str]]:
    session = load_session(user_id)
    if not session:
        return [], "Not connected to Canvas"

    canvas_url = session["canvas_url"]
    cookies = session["cookies"]

    if not start_date or not end_date:
        today = datetime.utcnow().date()
        start_date = (today - timedelta(days=365)).isoformat()
        end_date = (today + timedelta(days=365)).isoformat()

    all_events: List[CanvasCalendarEvent] = []
    seen_ids: set = set()

    def _fetch_api() -> Tuple[List[CanvasCalendarEvent], Optional[str]]:
        req = _build_requests_session(canvas_url, cookies)
        url = f"{canvas_url}/api/v1/calendar_events"
        params = {
            "per_page": 100,
            "start_date": start_date,
            "end_date": end_date,
        }
        data, err = _canvas_api_get_all(req, url, params)
        if err:
            return [], err

        events: List[CanvasCalendarEvent] = []
        for e in data:
            try:
                event_id = str(e.get("id") or "")
                if not event_id:
                    continue
                title = sanitize_text(e.get("title") or e.get("summary") or f"Event {event_id}")
                start_at = e.get("start_at") or e.get("start") or e.get("created_at")
                if not start_at:
                    continue
                end_at = e.get("end_at") or e.get("end")
                description = sanitize_text(e.get("description") or "")
                location = sanitize_text(e.get("location_name") or e.get("location") or "")
                html_url = e.get("html_url") or ""
                context_code = str(e.get("context_code") or "")
                course_id = None
                m = re.match(r"course_(\d+)", context_code)
                if m:
                    course_id = m.group(1)
                events.append(CanvasCalendarEvent(
                    id=event_id,
                    title=title,
                    start_at=start_at,
                    end_at=end_at,
                    description=description,
                    location=location,
                    html_url=html_url,
                    context_code=context_code,
                    course_id=course_id,
                ))
            except Exception:
                continue
        return events, None

    # 1. Try API first
    api_events, api_err = await asyncio.to_thread(_fetch_api)
    if api_err is None and api_events:
        for ev in api_events:
            if ev.id not in seen_ids:
                seen_ids.add(ev.id)
                all_events.append(ev)

    # 2. Fetch ICS feed (calendar deadlines, assignments, quizzes - often more complete)
    feed_url = _get_calendar_feed_url(session, canvas_url)
    if not feed_url:
        # Try to scrape it
        feed_url = await _scrape_calendar_feed_url_playwright(canvas_url, cookies)
        if feed_url:
            session["calendar_feed_url"] = feed_url
            save_session(user_id, session)

    if feed_url:
        ics_events, ics_err = await asyncio.to_thread(
            _fetch_ics_calendar_events, canvas_url, cookies, feed_url
        )
        if ics_err is None and ics_events:
            for ev in ics_events:
                ev_id = ev.id or f"{ev.start_at}-{ev.title}"
                if ev_id not in seen_ids:
                    seen_ids.add(ev_id)
                    all_events.append(ev)

    # Sort by start_at
    all_events.sort(key=lambda e: e.start_at or "")

    return all_events, None




async def scrape_modules(user_id: str, course_id: Optional[str] = None) -> Tuple[List[CanvasModule], Optional[str]]:
    """Scrape modules from Canvas"""
    session = load_session(user_id)
    if not session:
        return [], "Not connected to Canvas"
    
    if not PLAYWRIGHT_AVAILABLE:
        return [], "Playwright not available"
    
    canvas_url = session["canvas_url"]
    cookies = session["cookies"]
    
    print(f"[Canvas Scraper] Starting module scrape for {canvas_url}")
    
    modules = []
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            await context.add_cookies(cookies)
            
            # Get courses if course_id not specified
            courses, err = await scrape_courses(user_id)
            if err:
                await browser.close()
                return [], err
            
            # Filter courses if course_id specified
            if course_id:
                courses = [c for c in courses if c.id == course_id]
            
            # For each course, get modules
            for course in courses:
                module_page = None
                try:
                    url = f"{canvas_url}/courses/{course.id}/modules"
                    module_page = await context.new_page()
                    try:
                        await module_page.goto(url, wait_until='domcontentloaded', timeout=45000)
                        await asyncio.sleep(2)
                    except asyncio.TimeoutError:
                        try:
                            await module_page.goto(url, wait_until='load', timeout=45000)
                            await asyncio.sleep(2)
                        except asyncio.TimeoutError:
                            print(f"[Canvas Scraper] Timeout loading modules page for course {course.id}")
                            await module_page.close()
                            continue
                    
                    # Check if redirected to login
                    if '/login' in page.url or 'login.' in page.url:
                        print(f"[Canvas Scraper] Session expired checking course {course.id}")
                        await page.close()
                        continue
                    
                    # Wait for module content
                    try:
                        await module_page.wait_for_selector(
                            '.context_module, [class*="module"], .ig-list',
                            timeout=5000
                        )
                    except:
                        pass
                    
                    # Try to find module list
                    selectors = [
                        '.context_module',           # Standard
                        '[class*="context_module"]',  # Wildcard
                        '.module',                    # Generic
                        'li.module'                   # List item
                    ]
                    
                    module_elements = []
                    for selector in selectors:
                        try:
                            elements = await module_page.query_selector_all(selector)
                            if elements:
                                module_elements = elements
                                break
                        except:
                            continue
                    
                    for elem in module_elements:
                        try:
                            # Get module name
                            name_elem = await elem.query_selector('.ig-header-title, .module-name, h2, h3')
                            name = await name_elem.text_content() if name_elem else f"Module {len(modules) + 1}"
                            name = sanitize_text(name)
                            
                            # Get module ID from URL or data attribute
                            module_id = None
                            link = await elem.query_selector('a[href*="/modules/"]')
                            if link:
                                href = await link.get_attribute('href')
                                if href:
                                    match = re.search(r'/modules/(\d+)', href)
                                    if match:
                                        module_id = match.group(1)
                            
                            if not module_id:
                                module_id = f"module_{len(modules) + 1}"
                            
                            # Get module items
                            items = []
                            item_links = await elem.query_selector_all('.ig-list .ig-list-item a, .module_item a')
                            for item_link in item_links:
                                try:
                                    item_href = await item_link.get_attribute('href')
                                    item_name = await item_link.text_content()
                                    if item_href and item_name:
                                        items.append({
                                            "name": sanitize_text(item_name),
                                            "url": item_href if item_href.startswith('http') else f"{canvas_url}{item_href}"
                                        })
                                except:
                                    continue
                            
                            modules.append(CanvasModule(
                                id=module_id,
                                name=name,
                                course_id=course.id,
                                course_name=course.name,
                                html_url=f"{canvas_url}/courses/{course.id}/modules/{module_id}",
                                items=items
                            ))
                        except Exception as e:
                            print(f"[Canvas Scraper] Error parsing module: {e}")
                            continue
                    
                    await module_page.close()
                    module_page = None
                    
                except Exception as e:
                    print(f"[Canvas Scraper] Error loading modules for course {course.id}: {e}")
                    if module_page:
                        await module_page.close()
                    continue
            
            await browser.close()
            
            print(f"[Canvas Scraper] Total modules found: {len(modules)}")
            return modules, None
            
    except Exception as e:
        print(f"[Canvas Scraper] General error scraping modules: {e}")
        import traceback
        traceback.print_exc()
        return [], f"Error scraping modules: {str(e)}"


async def scrape_quizzes(user_id: str, course_id: Optional[str] = None) -> Tuple[List[CanvasQuiz], Optional[str]]:
    """Scrape quizzes from Canvas"""
    session = load_session(user_id)
    if not session:
        return [], "Not connected to Canvas"
    
    if not PLAYWRIGHT_AVAILABLE:
        return [], "Playwright not available"
    
    canvas_url = session["canvas_url"]
    cookies = session["cookies"]
    
    print(f"[Canvas Scraper] Starting quiz scrape for {canvas_url}")
    
    quizzes = []
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            await context.add_cookies(cookies)
            
            # Get courses if course_id not specified
            courses, err = await scrape_courses(user_id)
            if err:
                await browser.close()
                return [], err
            
            # Filter courses if course_id specified
            if course_id:
                courses = [c for c in courses if c.id == course_id]
            
            # For each course, get quizzes
            for course in courses:
                quiz_page = None
                try:
                    url = f"{canvas_url}/courses/{course.id}/quizzes"
                    quiz_page = await context.new_page()
                    try:
                        await quiz_page.goto(url, wait_until='domcontentloaded', timeout=45000)
                        await asyncio.sleep(2)
                    except asyncio.TimeoutError:
                        try:
                            await quiz_page.goto(url, wait_until='load', timeout=45000)
                            await asyncio.sleep(2)
                        except asyncio.TimeoutError:
                            print(f"[Canvas Scraper] Timeout loading quizzes page for course {course.id}")
                            await quiz_page.close()
                            continue
                    
                    # Check if redirected to login
                    if '/login' in quiz_page.url or 'login.' in quiz_page.url or 'unauthorized' in quiz_page.url.lower():
                        print(f"[Canvas Scraper] Session expired checking course {course.id}")
                        await quiz_page.close()
                        continue
                    
                    # Wait for quiz content
                    try:
                        await quiz_page.wait_for_selector(
                            '.quiz-list, .ig-list, .quiz, [class*="quiz"]',
                            timeout=5000
                        )
                    except:
                        pass
                    
                    # Try to find quiz list
                    selectors = [
                        '.quiz-list .quiz',          # Standard
                        '.ig-list .ig-row',          # Item groups
                        '.quiz',                     # Generic
                        'li.quiz',                   # List item
                        '[class*="quiz"]'            # Wildcard
                    ]
                    
                    quiz_elements = []
                    for selector in selectors:
                        try:
                            elements = await quiz_page.query_selector_all(selector)
                            if elements:
                                quiz_elements = elements
                                break
                        except:
                            continue
                    
                    for elem in quiz_elements:
                        try:
                            # Get quiz link and ID
                            link = await elem.query_selector('a.ig-title, a[href*="/quizzes/"]')
                            
                            if not link:
                                tag = await elem.evaluate('el => el.tagName')
                                if tag == 'A':
                                    link = elem
                            
                            if not link:
                                continue
                            
                            href = await link.get_attribute('href')
                            if not href:
                                continue
                            
                            quiz_id_match = re.search(r'/quizzes/(\d+)', href)
                            if not quiz_id_match:
                                continue
                            
                            quiz_id = quiz_id_match.group(1)
                            name = await link.text_content()
                            
                            # Get due date
                            due_at = None
                            try:
                                due_el = await elem.query_selector('.assignment-date-due, .due-date')
                                if due_el:
                                    due_text = await due_el.text_content()
                                    due_at = parse_due_date(due_text)
                            except:
                                pass
                            
                            # Get points
                            points = 0
                            try:
                                points_el = await elem.query_selector('.points_possible, .score-display')
                                if points_el:
                                    points_text = await points_el.text_content()
                                    points = extract_points(points_text)
                            except:
                                pass
                            
                            quizzes.append(CanvasQuiz(
                                id=quiz_id,
                                name=sanitize_text(name) if name else f"Quiz {quiz_id}",
                                course_id=course.id,
                                course_name=course.name,
                                due_at=due_at,
                                points_possible=points,
                                html_url=f"{canvas_url}{href}" if href.startswith('/') else href,
                                quiz_type="assignment" if "/assignments/" in href else "quiz"
                            ))
                        except Exception as e:
                            print(f"[Canvas Scraper] Error parsing quiz: {e}")
                            continue
                    
                    await quiz_page.close()
                    quiz_page = None
                    
                except Exception as e:
                    print(f"[Canvas Scraper] Error loading quizzes for course {course.id}: {e}")
                    if quiz_page:
                        await quiz_page.close()
                    continue
            
            await browser.close()
            
            print(f"[Canvas Scraper] Total quizzes found: {len(quizzes)}")
            return quizzes, None
            
    except Exception as e:
        print(f"[Canvas Scraper] General error scraping quizzes: {e}")
        import traceback
        traceback.print_exc()
        return [], f"Error scraping quizzes: {str(e)}"


def parse_due_date(due_text: str) -> Optional[str]:
    """Parse due date text into ISO format"""
    if not due_text:
        return None
    
    # Clean up the text
    due_text = due_text.strip()
    due_text = re.sub(r'^\s*due\s*[:\-]?\s*', '', due_text, flags=re.IGNORECASE)
    due_text = re.sub(r'\s+by\s+', ' at ', due_text, flags=re.IGNORECASE)
    due_text = re.sub(r'\s+', ' ', due_text).strip()
    
    # Try various date formats
    date_formats = [
        "%b %d, %Y at %I:%M%p",
        "%b %d, %Y %I:%M%p",
        "%b %d at %I:%M%p",
        "%B %d, %Y at %I:%M%p",
        "%B %d, %Y %I:%M%p",
        "%m/%d/%Y %I:%M%p",
        "%m/%d/%Y at %I:%M%p",
        "%Y-%m-%d %H:%M",
        "%b %d",
        "%B %d"
    ]
    
    candidate_texts = [due_text]
    lower = due_text.lower()
    if lower != due_text:
        candidate_texts.append(lower)
    titled = lower.title()
    if titled not in candidate_texts:
        candidate_texts.append(titled)

    for fmt in date_formats:
        for text in candidate_texts:
            try:
                dt = datetime.strptime(text, fmt)
                if dt.year == 1900:
                    dt = dt.replace(year=datetime.now().year)
                return dt.isoformat()
            except ValueError:
                continue
    
    return None


def extract_points(points_text: str) -> float:
    """Extract numeric points from text"""
    if not points_text:
        return 0
    
    match = re.search(r'(\d+(?:\.\d+)?)', points_text)
    if match:
        return float(match.group(1))
    return 0


# Synchronous wrappers for Flask routes
def scrape_courses_sync(user_id: str) -> Tuple[List[Dict], Optional[str]]:
    """Synchronous wrapper for scraping courses"""
    courses, error = asyncio.run(scrape_courses(user_id))
    return [asdict(c) for c in courses], error


def scrape_assignments_sync(user_id: str) -> Tuple[List[Dict], Optional[str]]:
    """Synchronous wrapper for scraping assignments"""
    assignments, error = asyncio.run(scrape_assignments(user_id))
    return [asdict(a) for a in assignments], error


def scrape_calendar_events_sync(user_id: str) -> Tuple[List[Dict], Optional[str]]:
    """Synchronous wrapper for scraping calendar events"""
    events, error = asyncio.run(scrape_calendar_events(user_id))
    return [asdict(e) for e in events], error


def scrape_calendar_events_range_sync(user_id: str, start_date: Optional[str], end_date: Optional[str]) -> Tuple[List[Dict], Optional[str]]:
    events, error = asyncio.run(scrape_calendar_events(user_id, start_date=start_date, end_date=end_date))
    return [asdict(e) for e in events], error


async def _scrape_grades_playwright(user_id: str, canvas_url: str, cookies: List[Dict], course_id: Optional[str]) -> Tuple[List[Dict], Optional[str]]:
    """Scrape grades from course grades pages when API doesn't return them."""
    if not PLAYWRIGHT_AVAILABLE:
        return [], "Playwright not available"

    courses, err = await scrape_courses(user_id)
    if err or not courses:
        return [], err or "No courses found"

    if course_id:
        courses = [c for c in courses if c.id == course_id]

    grades: List[Dict] = []
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            await context.add_cookies(cookies)

            for course in courses:
                page = await context.new_page()
                try:
                    url = f"{canvas_url}/courses/{course.id}/grades"
                    await page.goto(url, wait_until='domcontentloaded', timeout=20000)
                    await asyncio.sleep(2)

                    if '/login' in page.url:
                        await page.close()
                        continue

                    # Extract grade from the grades page
                    grade_data = await page.evaluate("""
                        () => {
                            const result = { current_score: null, current_grade: null, final_score: null, final_grade: null };
                            // Look for grade display - Canvas shows "X%" or letter grade
                            const scoreEl = document.querySelector('[class*="grade-summary"], .grade, [data-testid="grade"]');
                            if (scoreEl) {
                                const text = scoreEl.innerText || '';
                                const pct = text.match(/([\\d.]+)\\s*%?/);
                                if (pct) result.current_score = parseFloat(pct[1]);
                                else if (text.trim()) result.current_grade = text.trim();
                            }
                            // Alternative: look for "Final Grade" or "Current Grade" labels
                            const labels = document.querySelectorAll('[class*="Grade"], .ic-Label, span');
                            for (const el of labels) {
                                const t = (el.innerText || '').toLowerCase();
                                const next = el.nextElementSibling || el.parentElement?.querySelector('.ic-Form-control');
                                const val = next?.innerText?.trim();
                                if (t.includes('current') || t.includes('total')) {
                                    const m = val?.match(/([\\d.]+)/);
                                    if (m && !result.current_score) result.current_score = parseFloat(m[1]);
                                    if (val && !result.current_grade) result.current_grade = val;
                                }
                                if (t.includes('final') && val) {
                                    const m = val.match(/([\\d.]+)/);
                                    if (m) result.final_score = parseFloat(m[1]);
                                    result.final_grade = val;
                                }
                            }
                            return result;
                        }
                    """)

                    scores = grade_data or {}
                    grades.append({
                        "course_id": course.id,
                        "course_name": course.name,
                        "course_code": course.course_code,
                        "current_score": scores.get("current_score"),
                        "current_grade": scores.get("current_grade"),
                        "final_score": scores.get("final_score"),
                        "final_grade": scores.get("final_grade"),
                        "html_url": f"{canvas_url}/courses/{course.id}/grades",
                    })
                except Exception as e:
                    print(f"[Canvas Scraper] Error scraping grades for course {course.id}: {e}")
                finally:
                    await page.close()

            await browser.close()

    except Exception as e:
        print(f"[Canvas Scraper] Playwright grades scrape failed: {e}")
        return [], str(e)

    return grades, None


def scrape_grades_sync(user_id: str, course_id: Optional[str] = None) -> Tuple[List[Dict], Optional[str]]:
    session = load_session(user_id)
    if not session:
        return [], "Not connected to Canvas"

    canvas_url = session["canvas_url"]
    cookies = session["cookies"]

    def _fetch_api() -> Tuple[List[Dict], Optional[str]]:
        req = _build_requests_session(canvas_url, cookies)
        url = f"{canvas_url}/api/v1/users/self/enrollments"
        params = {
            "per_page": 100,
            "type[]": ["StudentEnrollment"],
            "state[]": ["active"],
            "include[]": ["grades", "course"],
        }
        data, err = _canvas_api_get_all(req, url, params)
        if err:
            return [], err

        grades: List[Dict] = []
        for enr in data:
            try:
                course = enr.get("course") or {}
                cid = str(course.get("id") or enr.get("course_id") or "")
                if not cid:
                    continue
                if course_id and str(course_id) != cid:
                    continue
                course_name = sanitize_text(course.get("name") or "")
                course_code = sanitize_text(course.get("course_code") or "")
                g = enr.get("grades") or {}
                grades.append({
                    "course_id": cid,
                    "course_name": course_name,
                    "course_code": course_code,
                    "current_score": g.get("current_score"),
                    "current_grade": g.get("current_grade"),
                    "final_score": g.get("final_score"),
                    "final_grade": g.get("final_grade"),
                    "html_url": f"{canvas_url}/courses/{cid}/grades",
                })
            except Exception:
                continue
        return grades, None

    grades, err = asyncio.run(asyncio.to_thread(_fetch_api))

    # Fallback to Playwright scraping if API returned empty or no actual grade data
    if (err or not grades or all(
        g.get("current_score") is None and g.get("current_grade") is None and g.get("final_score") is None
        for g in grades
    )):
        scraped, scrape_err = asyncio.run(_scrape_grades_playwright(user_id, canvas_url, cookies, course_id))
        if not scrape_err and scraped:
            return scraped, None
        if err:
            return grades if grades else [], err

    return grades, None


def scrape_modules_sync(user_id: str, course_id: Optional[str] = None) -> Tuple[List[Dict], Optional[str]]:
    """Synchronous wrapper for scraping modules"""
    modules, error = asyncio.run(scrape_modules(user_id, course_id))
    return [asdict(m) for m in modules], error


def scrape_quizzes_sync(user_id: str, course_id: Optional[str] = None) -> Tuple[List[Dict], Optional[str]]:
    """Synchronous wrapper for scraping quizzes"""
    quizzes, error = asyncio.run(scrape_quizzes(user_id, course_id))
    return [asdict(q) for q in quizzes], error


def get_session_info(user_id: str) -> Optional[Dict]:
    """Get session info for user"""
    session = load_session(user_id)
    if not session:
        return None
    
    return {
        "canvas_url": session.get("canvas_url"),
        "user_name": session.get("user_name", "Canvas User"),
        "connected_at": session.get("connected_at"),
        "last_sync": session.get("last_sync")
    }
