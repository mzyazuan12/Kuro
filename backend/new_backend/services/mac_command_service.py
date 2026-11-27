"""
Mac Command Service

Provides safe access to macOS system commands for the agent controller.
Allows the agent to control the computer, open apps, manage windows, etc.

SECURITY: File deletion commands (rm, rmdir, unlink, srm, trash) are explicitly BLOCKED.
"""

import subprocess
import shlex
import logging
import re
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class CommandCategory(Enum):
    """Categories of Mac commands."""
    APP_CONTROL = "app_control"           # Open, launch, close apps
    WINDOW_MANAGEMENT = "window_management"  # Resize, move, focus windows
    SYSTEM_INFO = "system_info"           # Get system information
    VOLUME_CONTROL = "volume_control"     # Audio control
    DISPLAY = "display"                   # Screen brightness, dark mode
    NETWORK = "network"                   # Network utilities (safe ones)
    FILE_OPERATIONS = "file_operations"   # Create, copy, move (NOT delete)
    CLIPBOARD = "clipboard"               # Copy/paste clipboard
    NOTIFICATIONS = "notifications"       # System notifications
    KEYBOARD = "keyboard"                 # Keyboard shortcuts, input
    FINDER = "finder"                     # Safe Finder operations
    SPOTLIGHT = "spotlight"               # Search functionality
    SCREENSHOT = "screenshot"             # Screen capture
    CUSTOM = "custom"                     # Custom osascript commands


@dataclass
class CommandResult:
    """Result of executing a Mac command."""
    success: bool
    output: str
    error: Optional[str] = None
    command_type: str = ""
    blocked: bool = False
    blocked_reason: Optional[str] = None


# Commands/patterns that are BLOCKED for file safety
BLOCKED_PATTERNS = [
    # Delete commands
    r'\brm\b',
    r'\brmdir\b', 
    r'\bunlink\b',
    r'\bsrm\b',
    r'\btrash\b',
    r'delete\s+file',
    r'delete\s+folder',
    r'delete\s+directory',
    # Dangerous system operations
    r'\bsudo\b\s+rm',
    r'\bsudo\b\s+rmdir',
    r'\bsudo\b\s+-rf\b',
    r'-rf\s+/',
    r'-rf\s+~',
    r'--no-preserve-root',
    # AppleScript delete patterns
    r'move\s+.*\s+to\s+trash',
    r'delete\s+\(',
    # Dangerous wildcards with rm
    r'rm\s+.*\*',
    r'rm\s+-r',
    r'rm\s+-f',
]

# Allowed safe command prefixes
ALLOWED_COMMAND_PREFIXES = [
    'open',
    'osascript',
    'say',
    'afplay',
    'caffeinate',
    'screencapture',
    'pbcopy',
    'pbpaste',
    'defaults',
    'pmset',
    'networksetup',
    'airport',
    'scutil',
    'system_profiler',
    'sw_vers',
    'uname',
    'hostname',
    'whoami',
    'date',
    'uptime',
    'top',
    'ps',
    'kill',
    'killall',
    'launchctl',
    'diskutil',
    'df',
    'du',
    'find',
    'locate',
    'mdfind',
    'mdls',
    'xattr',
    'ls',
    'cat',
    'head',
    'tail',
    'grep',
    'awk',
    'sed',
    'curl',
    'wget',
    'ping',
    'traceroute',
    'nslookup',
    'dig',
    'ifconfig',
    'netstat',
    'lsof',
    'which',
    'where',
    'file',
    'stat',
    'mkdir',
    'touch',
    'cp',
    'mv',
    'ln',
    'chmod',
    'chown',
    'chgrp',
    'echo',
    'printf',
    'tee',
    'wc',
    'sort',
    'uniq',
    'diff',
    'cmp',
    'zip',
    'unzip',
    'tar',
    'gzip',
    'gunzip',
    'bzip2',
    'bunzip2',
    'xz',
    'python',
    'python3',
    'pip',
    'pip3',
    'node',
    'npm',
    'npx',
    'yarn',
    'pnpm',
    'brew',
    'git',
    'code',
    'vim',
    'nano',
    'emacs',
    'less',
    'more',
    'clear',
    'reset',
    'tput',
    'stty',
    'env',
    'export',
    'set',
    'alias',
    'source',
]


class MacCommandService:
    """
    Service for executing safe Mac system commands.
    
    Provides access to macOS functionality while explicitly blocking
    any file deletion operations for safety.
    """
    
    def __init__(self):
        self._blocked_patterns = [re.compile(p, re.IGNORECASE) for p in BLOCKED_PATTERNS]
        logger.info("MacCommandService initialized with safety blocks enabled")
    
    def _is_command_blocked(self, command: str) -> Tuple[bool, Optional[str]]:
        """
        Check if a command is blocked for safety.
        
        Returns:
            (is_blocked, reason)
        """
        command_lower = command.lower()
        
        for pattern in self._blocked_patterns:
            if pattern.search(command):
                return True, f"Command blocked: contains dangerous pattern '{pattern.pattern}'"
        
        # Additional safety checks
        if 'rm ' in command_lower or command_lower.startswith('rm'):
            return True, "File deletion (rm) is not allowed"
        
        if 'rmdir ' in command_lower or command_lower.startswith('rmdir'):
            return True, "Directory deletion (rmdir) is not allowed"
        
        if 'trash' in command_lower and 'move' in command_lower:
            return True, "Moving to trash is not allowed"
            
        return False, None
    
    def _is_command_allowed(self, command: str) -> bool:
        """Check if command starts with an allowed prefix."""
        # Get the first word of the command
        parts = shlex.split(command) if command else []
        if not parts:
            return False
        
        first_word = parts[0]
        # Allow if it starts with an allowed prefix
        for prefix in ALLOWED_COMMAND_PREFIXES:
            if first_word == prefix or first_word.endswith('/' + prefix):
                return True
        
        # Allow osascript-based commands
        if command.strip().startswith('osascript'):
            return True
            
        return False
    
    def execute_command(
        self, 
        command: str, 
        timeout: int = 30,
        shell: bool = True
    ) -> CommandResult:
        """
        Execute a shell command safely.
        
        Args:
            command: The shell command to execute
            timeout: Timeout in seconds
            shell: Whether to use shell execution
            
        Returns:
            CommandResult with output or error
        """
        if not command or not command.strip():
            return CommandResult(
                success=False,
                output="",
                error="No command provided",
                command_type="shell"
            )
        
        # Safety check - is command blocked?
        is_blocked, reason = self._is_command_blocked(command)
        if is_blocked:
            logger.warning(f"Blocked command: {command[:100]} - {reason}")
            return CommandResult(
                success=False,
                output="",
                error=reason,
                command_type="shell",
                blocked=True,
                blocked_reason=reason
            )
        
        try:
            logger.info(f"Executing command: {command[:100]}...")
            
            result = subprocess.run(
                command,
                shell=shell,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            if result.returncode == 0:
                return CommandResult(
                    success=True,
                    output=result.stdout.strip(),
                    command_type="shell"
                )
            else:
                return CommandResult(
                    success=False,
                    output=result.stdout.strip(),
                    error=result.stderr.strip() or f"Command failed with code {result.returncode}",
                    command_type="shell"
                )
                
        except subprocess.TimeoutExpired:
            return CommandResult(
                success=False,
                output="",
                error=f"Command timed out after {timeout} seconds",
                command_type="shell"
            )
        except Exception as e:
            logger.exception(f"Command execution failed: {e}")
            return CommandResult(
                success=False,
                output="",
                error=str(e),
                command_type="shell"
            )
    
    def run_applescript(self, script: str, timeout: int = 30) -> CommandResult:
        """
        Execute an AppleScript command.
        
        Args:
            script: The AppleScript code to execute
            timeout: Timeout in seconds
            
        Returns:
            CommandResult with output or error
        """
        if not script or not script.strip():
            return CommandResult(
                success=False,
                output="",
                error="No script provided",
                command_type="applescript"
            )
        
        # Safety check for AppleScript
        is_blocked, reason = self._is_command_blocked(script)
        if is_blocked:
            logger.warning(f"Blocked AppleScript: {script[:100]} - {reason}")
            return CommandResult(
                success=False,
                output="",
                error=reason,
                command_type="applescript",
                blocked=True,
                blocked_reason=reason
            )
        
        try:
            logger.info(f"Executing AppleScript: {script[:100]}...")
            
            result = subprocess.run(
                ['osascript', '-e', script],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            if result.returncode == 0:
                return CommandResult(
                    success=True,
                    output=result.stdout.strip(),
                    command_type="applescript"
                )
            else:
                return CommandResult(
                    success=False,
                    output=result.stdout.strip(),
                    error=result.stderr.strip() or f"AppleScript failed with code {result.returncode}",
                    command_type="applescript"
                )
                
        except subprocess.TimeoutExpired:
            return CommandResult(
                success=False,
                output="",
                error=f"AppleScript timed out after {timeout} seconds",
                command_type="applescript"
            )
        except Exception as e:
            logger.exception(f"AppleScript execution failed: {e}")
            return CommandResult(
                success=False,
                output="",
                error=str(e),
                command_type="applescript"
            )
    
    # =================================================================
    # HIGH-LEVEL HELPER METHODS
    # =================================================================
    
    def open_app(self, app_name: str) -> CommandResult:
        """Open an application by name."""
        return self.execute_command(f'open -a "{app_name}"')
    
    def open_url(self, url: str) -> CommandResult:
        """Open a URL in the default browser."""
        return self.execute_command(f'open "{url}"')

    def set_wallpaper(self, image_path: str) -> CommandResult:
        """Set desktop wallpaper for all spaces/desktops."""
        safe_path = str(image_path or "").strip()
        if not safe_path:
            return CommandResult(
                success=False,
                output="",
                error="No image path provided for wallpaper",
                command_type="applescript",
            )

        escaped_path = safe_path.replace("\\", "\\\\").replace('"', '\\"')
        script = f'''
set wallpaperFile to POSIX file "{escaped_path}"
tell application "System Events"
    tell every desktop
        set picture to wallpaperFile
    end tell
end tell
'''
        return self.run_applescript(script)
    
    def open_file(self, file_path: str) -> CommandResult:
        """Open a file with the default application."""
        return self.execute_command(f'open "{file_path}"')
    
    def open_folder(self, folder_path: str) -> CommandResult:
        """Open a folder in Finder."""
        return self.execute_command(f'open "{folder_path}"')
    
    def quit_app(self, app_name: str, force: bool = False) -> CommandResult:
        """Quit an application."""
        if force:
            return self.execute_command(f'killall "{app_name}"')
        else:
            return self.run_applescript(f'tell application "{app_name}" to quit')
    
    def hide_app(self, app_name: str) -> CommandResult:
        """Hide an application."""
        return self.run_applescript(f'tell application "System Events" to set visible of process "{app_name}" to false')
    
    def activate_app(self, app_name: str) -> CommandResult:
        """Bring an application to the foreground."""
        return self.run_applescript(f'tell application "{app_name}" to activate')
    
    def get_frontmost_app(self) -> CommandResult:
        """Get the name of the frontmost application."""
        return self.run_applescript('tell application "System Events" to get name of first application process whose frontmost is true')
    
    def get_running_apps(self) -> CommandResult:
        """Get a list of running applications."""
        return self.run_applescript('tell application "System Events" to get name of every application process whose background only is false')
    
    def set_volume(self, level: int) -> CommandResult:
        """Set system volume (0-100)."""
        level = max(0, min(100, level))
        # AppleScript uses 0-7 scale
        scaled = int(level * 7 / 100)
        return self.run_applescript(f'set volume output volume {level}')
    
    def get_volume(self) -> CommandResult:
        """Get current system volume."""
        return self.run_applescript('output volume of (get volume settings)')
    
    def mute(self) -> CommandResult:
        """Mute system audio."""
        return self.run_applescript('set volume with output muted')
    
    def unmute(self) -> CommandResult:
        """Unmute system audio."""
        return self.run_applescript('set volume without output muted')
    
    def say(self, text: str, voice: Optional[str] = None) -> CommandResult:
        """Speak text using text-to-speech."""
        if voice:
            return self.execute_command(f'say -v "{voice}" "{text}"')
        return self.execute_command(f'say "{text}"')
    
    def get_clipboard(self) -> CommandResult:
        """Get clipboard contents."""
        return self.execute_command('pbpaste')
    
    def set_clipboard(self, text: str) -> CommandResult:
        """Set clipboard contents."""
        # Escape the text for echo
        escaped_text = text.replace("'", "'\"'\"'")
        return self.execute_command(f"echo '{escaped_text}' | pbcopy")
    
    def take_screenshot(self, file_path: Optional[str] = None, interactive: bool = False) -> CommandResult:
        """Take a screenshot."""
        if interactive:
            return self.execute_command('screencapture -i' + (f' "{file_path}"' if file_path else ''))
        elif file_path:
            return self.execute_command(f'screencapture "{file_path}"')
        else:
            return self.execute_command('screencapture -c')  # To clipboard
    
    def show_notification(
        self, 
        title: str, 
        message: str, 
        sound: Optional[str] = None
    ) -> CommandResult:
        """Show a system notification."""
        script = f'display notification "{message}" with title "{title}"'
        if sound:
            script += f' sound name "{sound}"'
        return self.run_applescript(script)
    
    def show_dialog(
        self, 
        message: str, 
        title: str = "Agent", 
        buttons: Optional[List[str]] = None
    ) -> CommandResult:
        """Show a dialog box and return the clicked button."""
        buttons = buttons or ["OK"]
        buttons_str = ', '.join([f'"{b}"' for b in buttons])
        script = f'display dialog "{message}" with title "{title}" buttons {{{buttons_str}}}'
        return self.run_applescript(script)
    
    def get_system_info(self) -> CommandResult:
        """Get basic system information."""
        return self.execute_command('system_profiler SPSoftwareDataType SPHardwareDataType -detailLevel mini')
    
    def get_macos_version(self) -> CommandResult:
        """Get macOS version."""
        return self.execute_command('sw_vers')
    
    def get_disk_usage(self) -> CommandResult:
        """Get disk usage information."""
        return self.execute_command('df -h')
    
    def get_memory_usage(self) -> CommandResult:
        """Get memory usage information."""
        return self.execute_command('vm_stat')
    
    def get_cpu_usage(self) -> CommandResult:
        """Get CPU usage information."""
        return self.execute_command('top -l 1 -n 0 | head -10')
    
    def get_battery_info(self) -> CommandResult:
        """Get battery information."""
        return self.execute_command('pmset -g batt')
    
    def get_wifi_info(self) -> CommandResult:
        """Get WiFi network information."""
        return self.execute_command('/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -I')
    
    def list_directory(self, path: str = ".") -> CommandResult:
        """List directory contents."""
        return self.execute_command(f'ls -la "{path}"')
    
    def create_directory(self, path: str) -> CommandResult:
        """Create a new directory."""
        return self.execute_command(f'mkdir -p "{path}"')
    
    def copy_file(self, source: str, destination: str) -> CommandResult:
        """Copy a file or directory."""
        return self.execute_command(f'cp -r "{source}" "{destination}"')
    
    def move_file(self, source: str, destination: str) -> CommandResult:
        """Move a file or directory."""
        return self.execute_command(f'mv "{source}" "{destination}"')
    
    def create_file(self, path: str, content: str = "") -> CommandResult:
        """Create a new file with optional content."""
        if content:
            escaped_content = content.replace("'", "'\"'\"'")
            return self.execute_command(f"echo '{escaped_content}' > \"{path}\"")
        return self.execute_command(f'touch "{path}"')
    
    def read_file(self, path: str) -> CommandResult:
        """Read file contents."""
        return self.execute_command(f'cat "{path}"')
    
    def search_files(self, query: str, path: str = "~") -> CommandResult:
        """Search for files using Spotlight."""
        return self.execute_command(f'mdfind -onlyin "{path}" "{query}"')
    
    def press_key(self, key_code: int) -> CommandResult:
        """Press a key by key code."""
        return self.run_applescript(f'tell application "System Events" to key code {key_code}')
    
    def keystroke(self, text: str) -> CommandResult:
        """Type a keystroke sequence."""
        return self.run_applescript(f'tell application "System Events" to keystroke "{text}"')
    
    def keystroke_with_modifier(
        self, 
        text: str, 
        modifiers: List[str]
    ) -> CommandResult:
        """Type a keystroke with modifiers (command, control, option, shift)."""
        mod_str = ', '.join([f'{m} down' for m in modifiers])
        return self.run_applescript(
            f'tell application "System Events" to keystroke "{text}" using {{{mod_str}}}'
        )
    
    def set_brightness(self, level: float) -> CommandResult:
        """Set screen brightness (0.0 to 1.0)."""
        level = max(0.0, min(1.0, level))
        return self.execute_command(f'brightness {level}')
    
    def toggle_dark_mode(self) -> CommandResult:
        """Toggle dark mode."""
        return self.run_applescript(
            'tell app "System Events" to tell appearance preferences to set dark mode to not dark mode'
        )
    
    def get_dark_mode(self) -> CommandResult:
        """Check if dark mode is enabled."""
        return self.run_applescript(
            'tell app "System Events" to tell appearance preferences to get dark mode'
        )
    
    def sleep_display(self) -> CommandResult:
        """Put display to sleep."""
        return self.execute_command('pmset displaysleepnow')
    
    def prevent_sleep(self, duration_seconds: int = 3600) -> CommandResult:
        """Prevent Mac from sleeping for a duration."""
        return self.execute_command(f'caffeinate -t {duration_seconds} &')
    
    def minimize_all_windows(self) -> CommandResult:
        """Minimize all windows (Show Desktop)."""
        return self.run_applescript(
            'tell application "System Events" to key code 103 using {command down, option down}'
        )
    
    def get_window_list(self, app_name: Optional[str] = None) -> CommandResult:
        """Get list of windows, optionally for a specific app."""
        if app_name:
            return self.run_applescript(
                f'tell application "System Events" to get name of every window of process "{app_name}"'
            )
        return self.run_applescript(
            'tell application "System Events" to get name of every window of every process'
        )
    
    def resize_window(
        self, 
        app_name: str, 
        width: int, 
        height: int, 
        x: int = 0, 
        y: int = 0
    ) -> CommandResult:
        """Resize and position a window."""
        return self.run_applescript(f'''
            tell application "System Events"
                tell process "{app_name}"
                    set position of window 1 to {{{x}, {y}}}
                    set size of window 1 to {{{width}, {height}}}
                end tell
            end tell
        ''')
    
    def maximize_window(self, app_name: str) -> CommandResult:
        """Maximize the frontmost window of an app."""
        return self.run_applescript(f'''
            tell application "System Events"
                tell process "{app_name}"
                    set value of attribute "AXFullScreen" of window 1 to true
                end tell
            end tell
        ''')
    
    def minimize_window(self, app_name: str = None) -> CommandResult:
        """Minimize the frontmost window."""
        if app_name:
            return self.run_applescript(f'''
                tell application "{app_name}" to set miniaturized of front window to true
            ''')
        return self.keystroke_with_modifier('m', ['command'])
    
    def close_window(self, app_name: str = None) -> CommandResult:
        """Close the frontmost window."""
        if app_name:
            return self.run_applescript(f'''
                tell application "{app_name}" to close front window
            ''')
        return self.keystroke_with_modifier('w', ['command'])
    
    def close_all_windows(self, app_name: str) -> CommandResult:
        """Close all windows of an app."""
        return self.run_applescript(f'''
            tell application "{app_name}" to close every window
        ''')
    
    def cycle_windows(self) -> CommandResult:
        """Cycle through windows of current app (Cmd+`)."""
        return self.keystroke_with_modifier('`', ['command'])
    
    def cycle_apps(self) -> CommandResult:
        """Cycle through applications (Cmd+Tab)."""
        return self.keystroke_with_modifier('Tab', ['command'])
    
    def cycle_apps_reverse(self) -> CommandResult:
        """Cycle through applications backwards (Cmd+Shift+Tab)."""
        return self.keystroke_with_modifier('Tab', ['command', 'shift'])
    
    # =================================================================
    # MISSION CONTROL & SPACES
    # =================================================================
    
    def show_mission_control(self) -> CommandResult:
        """Show Mission Control (Control+Up or F3)."""
        return self.run_applescript(
            'tell application "System Events" to key code 126 using control down'
        )
    
    def hide_mission_control(self) -> CommandResult:
        """Hide Mission Control."""
        return self.run_applescript(
            'tell application "System Events" to key code 126 using control down'
        )
    
    def show_app_windows(self) -> CommandResult:
        """Show App Windows / App Exposé (Control+Down)."""
        return self.run_applescript(
            'tell application "System Events" to key code 125 using control down'
        )
    
    def show_desktop(self) -> CommandResult:
        """Show Desktop (F11 or Cmd+Option+M)."""
        return self.run_applescript(
            'tell application "System Events" to key code 103 using {command down, option down}'
        )
    
    def move_to_space_left(self) -> CommandResult:
        """Move to left Space (Control+Left)."""
        return self.run_applescript(
            'tell application "System Events" to key code 123 using control down'
        )
    
    def move_to_space_right(self) -> CommandResult:
        """Move to right Space (Control+Right)."""
        return self.run_applescript(
            'tell application "System Events" to key code 124 using control down'
        )
    
    def move_to_space(self, space_number: int) -> CommandResult:
        """Move to specific Space (Control+number)."""
        return self.run_applescript(f'''
            tell application "System Events" to key code {17 + space_number} using control down
        ''')
    
    def create_new_space(self) -> CommandResult:
        """Create a new Space."""
        # Uses Mission Control gesture
        return self.run_applescript('''
            tell application "System Events"
                key code 126 using control down
                delay 0.5
                click button 1 of group 2 of group 1 of group 1 of process "Dock"
            end tell
        ''')
    
    # =================================================================
    # LAUNCHPAD & DASHBOARD
    # =================================================================
    
    def open_launchpad(self) -> CommandResult:
        """Open Launchpad."""
        return self.execute_command('open -a Launchpad')
    
    def close_launchpad(self) -> CommandResult:
        """Close Launchpad (Escape)."""
        return self.run_applescript(
            'tell application "System Events" to key code 53'
        )
    
    # =================================================================
    # SPOTLIGHT & SEARCH
    # =================================================================
    
    def open_spotlight(self) -> CommandResult:
        """Open Spotlight search (Cmd+Space)."""
        return self.keystroke_with_modifier(' ', ['command'])
    
    def spotlight_search(self, query: str) -> CommandResult:
        """Open Spotlight and search for something."""
        return self.run_applescript(f'''
            tell application "System Events"
                keystroke " " using command down
                delay 0.3
                keystroke "{query}"
            end tell
        ''')
    
    # =================================================================
    # DOCK CONTROL
    # =================================================================
    
    def toggle_dock_autohide(self) -> CommandResult:
        """Toggle Dock auto-hide."""
        return self.execute_command(
            'defaults write com.apple.dock autohide -bool true && killall Dock'
        )
    
    def show_dock(self) -> CommandResult:
        """Force Dock to show."""
        return self.execute_command(
            'defaults write com.apple.dock autohide -bool false && killall Dock'
        )
    
    def restart_dock(self) -> CommandResult:
        """Restart the Dock."""
        return self.execute_command('killall Dock')
    
    def set_dock_size(self, size: int) -> CommandResult:
        """Set Dock icon size (16-128)."""
        size = max(16, min(128, size))
        return self.execute_command(
            f'defaults write com.apple.dock tilesize -int {size} && killall Dock'
        )
    
    # =================================================================
    # FINDER OPERATIONS
    # =================================================================
    
    def open_finder(self, path: str = None) -> CommandResult:
        """Open Finder window."""
        if path:
            return self.execute_command(f'open "{path}"')
        return self.execute_command('open -a Finder')
    
    def new_finder_window(self) -> CommandResult:
        """Open new Finder window."""
        return self.run_applescript(
            'tell application "Finder" to make new Finder window'
        )
    
    def go_to_folder(self, path: str) -> CommandResult:
        """Open Finder Go To Folder dialog with path."""
        return self.run_applescript(f'''
            tell application "Finder"
                activate
            end tell
            tell application "System Events"
                keystroke "g" using {{command down, shift down}}
                delay 0.3
                keystroke "{path}"
                delay 0.1
                key code 36
            end tell
        ''')
    
    def show_hidden_files(self, show: bool = True) -> CommandResult:
        """Show/hide hidden files in Finder."""
        value = 'true' if show else 'false'
        return self.execute_command(
            f'defaults write com.apple.finder AppleShowAllFiles -bool {value} && killall Finder'
        )
    
    def restart_finder(self) -> CommandResult:
        """Restart Finder."""
        return self.execute_command('killall Finder')
    
    def get_selected_finder_items(self) -> CommandResult:
        """Get paths of selected items in Finder."""
        return self.run_applescript('''
            tell application "Finder"
                set selectedItems to selection
                set pathList to {}
                repeat with i in selectedItems
                    set end of pathList to POSIX path of (i as text)
                end repeat
                return pathList
            end tell
        ''')
    
    def reveal_in_finder(self, file_path: str) -> CommandResult:
        """Reveal a file in Finder."""
        return self.execute_command(f'open -R "{file_path}"')
    
    def quick_look(self, file_path: str = None) -> CommandResult:
        """Trigger Quick Look on selected file (Space key)."""
        if file_path:
            return self.execute_command(f'qlmanage -p "{file_path}"')
        return self.run_applescript(
            'tell application "System Events" to key code 49'
        )
    
    def get_file_info(self, file_path: str) -> CommandResult:
        """Get Finder info about a file."""
        return self.run_applescript(f'''
            tell application "Finder"
                get properties of (POSIX file "{file_path}" as alias)
            end tell
        ''')
    
    def eject_disk(self, disk_name: str) -> CommandResult:
        """Eject a disk/volume."""
        return self.run_applescript(f'''
            tell application "Finder" to eject disk "{disk_name}"
        ''')
    
    def empty_trash(self, secure: bool = False) -> CommandResult:
        """Empty the Trash."""
        if secure:
            return self.run_applescript(
                'tell application "Finder" to empty the trash with security'
            )
        return self.run_applescript(
            'tell application "Finder" to empty the trash'
        )
    
    # =================================================================
    # TERMINAL OPERATIONS
    # =================================================================
    
    def open_terminal(self, path: str = None) -> CommandResult:
        """Open Terminal app."""
        if path:
            return self.run_applescript(f'''
                tell application "Terminal"
                    activate
                    do script "cd {path}"
                end tell
            ''')
        return self.execute_command('open -a Terminal')
    
    def terminal_run_command(self, command: str, new_window: bool = True) -> CommandResult:
        """Run a command in Terminal."""
        if new_window:
            return self.run_applescript(f'''
                tell application "Terminal"
                    activate
                    do script "{command}"
                end tell
            ''')
        else:
            return self.run_applescript(f'''
                tell application "Terminal"
                    activate
                    do script "{command}" in front window
                end tell
            ''')
    
    def new_terminal_tab(self) -> CommandResult:
        """Open new Terminal tab (Cmd+T)."""
        return self.run_applescript('''
            tell application "Terminal" to activate
            tell application "System Events" to keystroke "t" using command down
        ''')
    
    def clear_terminal(self) -> CommandResult:
        """Clear Terminal screen (Cmd+K)."""
        return self.run_applescript('''
            tell application "Terminal" to activate
            tell application "System Events" to keystroke "k" using command down
        ''')
    
    # =================================================================
    # PROCESS MANAGEMENT
    # =================================================================
    
    def list_processes(self, filter_str: str = None) -> CommandResult:
        """List running processes."""
        if filter_str:
            return self.execute_command(f'ps aux | grep -i "{filter_str}"')
        return self.execute_command('ps aux')
    
    def kill_process_by_pid(self, pid: int, force: bool = False) -> CommandResult:
        """Kill a process by PID."""
        if force:
            return self.execute_command(f'kill -9 {pid}')
        return self.execute_command(f'kill {pid}')
    
    def kill_process_by_name(self, name: str, force: bool = False) -> CommandResult:
        """Kill a process by name."""
        if force:
            return self.execute_command(f'killall -9 "{name}"')
        return self.execute_command(f'killall "{name}"')
    
    def get_process_info(self, pid: int) -> CommandResult:
        """Get detailed info about a process."""
        return self.execute_command(f'ps -p {pid} -o pid,ppid,user,%cpu,%mem,command')
    
    def get_app_processes(self) -> CommandResult:
        """Get list of app processes with memory usage."""
        return self.execute_command('ps -A -o pid,comm,%mem | head -50')
    
    def force_quit_app(self, app_name: str) -> CommandResult:
        """Force quit an application."""
        return self.execute_command(f'killall -9 "{app_name}"')
    
    def open_activity_monitor(self) -> CommandResult:
        """Open Activity Monitor."""
        return self.execute_command('open -a "Activity Monitor"')
    
    # =================================================================
    # KEYBOARD SHORTCUTS & INPUT
    # =================================================================
    
    def press_return(self) -> CommandResult:
        """Press Return/Enter key."""
        return self.run_applescript(
            'tell application "System Events" to key code 36'
        )
    
    def press_escape(self) -> CommandResult:
        """Press Escape key."""
        return self.run_applescript(
            'tell application "System Events" to key code 53'
        )
    
    def press_tab(self) -> CommandResult:
        """Press Tab key."""
        return self.run_applescript(
            'tell application "System Events" to key code 48'
        )
    
    def press_space(self) -> CommandResult:
        """Press Space key."""
        return self.run_applescript(
            'tell application "System Events" to key code 49'
        )
    
    def press_delete(self) -> CommandResult:
        """Press Delete/Backspace key."""
        return self.run_applescript(
            'tell application "System Events" to key code 51'
        )
    
    def press_forward_delete(self) -> CommandResult:
        """Press Forward Delete key."""
        return self.run_applescript(
            'tell application "System Events" to key code 117'
        )
    
    def press_arrow_up(self) -> CommandResult:
        """Press Up Arrow key."""
        return self.run_applescript(
            'tell application "System Events" to key code 126'
        )
    
    def press_arrow_down(self) -> CommandResult:
        """Press Down Arrow key."""
        return self.run_applescript(
            'tell application "System Events" to key code 125'
        )
    
    def press_arrow_left(self) -> CommandResult:
        """Press Left Arrow key."""
        return self.run_applescript(
            'tell application "System Events" to key code 123'
        )
    
    def press_arrow_right(self) -> CommandResult:
        """Press Right Arrow key."""
        return self.run_applescript(
            'tell application "System Events" to key code 124'
        )
    
    def press_function_key(self, fn_number: int) -> CommandResult:
        """Press function key (F1-F12)."""
        # F1=122, F2=120, F3=99, F4=118, F5=96, F6=97, F7=98, F8=100, F9=101, F10=109, F11=103, F12=111
        fn_codes = {1:122, 2:120, 3:99, 4:118, 5:96, 6:97, 7:98, 8:100, 9:101, 10:109, 11:103, 12:111}
        if fn_number in fn_codes:
            return self.run_applescript(
                f'tell application "System Events" to key code {fn_codes[fn_number]}'
            )
        return CommandResult(success=False, output="", error=f"Invalid function key: F{fn_number}")
    
    def copy(self) -> CommandResult:
        """Copy (Cmd+C)."""
        return self.keystroke_with_modifier('c', ['command'])
    
    def paste(self) -> CommandResult:
        """Paste (Cmd+V)."""
        return self.keystroke_with_modifier('v', ['command'])
    
    def cut(self) -> CommandResult:
        """Cut (Cmd+X)."""
        return self.keystroke_with_modifier('x', ['command'])
    
    def undo(self) -> CommandResult:
        """Undo (Cmd+Z)."""
        return self.keystroke_with_modifier('z', ['command'])
    
    def redo(self) -> CommandResult:
        """Redo (Cmd+Shift+Z)."""
        return self.keystroke_with_modifier('z', ['command', 'shift'])
    
    def select_all(self) -> CommandResult:
        """Select All (Cmd+A)."""
        return self.keystroke_with_modifier('a', ['command'])
    
    def save(self) -> CommandResult:
        """Save (Cmd+S)."""
        return self.keystroke_with_modifier('s', ['command'])
    
    def save_as(self) -> CommandResult:
        """Save As (Cmd+Shift+S)."""
        return self.keystroke_with_modifier('s', ['command', 'shift'])
    
    def new_file(self) -> CommandResult:
        """New File (Cmd+N)."""
        return self.keystroke_with_modifier('n', ['command'])
    
    def open_file_dialog(self) -> CommandResult:
        """Open File (Cmd+O)."""
        return self.keystroke_with_modifier('o', ['command'])
    
    def print_dialog(self) -> CommandResult:
        """Print (Cmd+P)."""
        return self.keystroke_with_modifier('p', ['command'])
    
    def find(self) -> CommandResult:
        """Find (Cmd+F)."""
        return self.keystroke_with_modifier('f', ['command'])
    
    def find_and_replace(self) -> CommandResult:
        """Find and Replace (Cmd+Option+F)."""
        return self.keystroke_with_modifier('f', ['command', 'option'])
    
    def zoom_in(self) -> CommandResult:
        """Zoom In (Cmd+Plus)."""
        return self.keystroke_with_modifier('=', ['command'])
    
    def zoom_out(self) -> CommandResult:
        """Zoom Out (Cmd+Minus)."""
        return self.keystroke_with_modifier('-', ['command'])
    
    def zoom_reset(self) -> CommandResult:
        """Reset Zoom (Cmd+0)."""
        return self.keystroke_with_modifier('0', ['command'])
    
    def refresh(self) -> CommandResult:
        """Refresh (Cmd+R)."""
        return self.keystroke_with_modifier('r', ['command'])
    
    def force_refresh(self) -> CommandResult:
        """Force Refresh (Cmd+Shift+R)."""
        return self.keystroke_with_modifier('r', ['command', 'shift'])
    
    # =================================================================
    # BLUETOOTH CONTROL
    # =================================================================
    
    def get_bluetooth_status(self) -> CommandResult:
        """Get Bluetooth power status."""
        return self.execute_command(
            'defaults read /Library/Preferences/com.apple.Bluetooth ControllerPowerState'
        )
    
    def toggle_bluetooth(self) -> CommandResult:
        """Toggle Bluetooth on/off using blueutil (if installed) or System Preferences."""
        # Try blueutil first (brew install blueutil)
        result = self.execute_command('which blueutil')
        if result.success and result.output:
            return self.execute_command('blueutil -p toggle')
        # Fallback to opening System Preferences
        return self.run_applescript('''
            tell application "System Preferences"
                activate
                reveal pane id "com.apple.preferences.Bluetooth"
            end tell
        ''')
    
    # =================================================================
    # WIFI CONTROL
    # =================================================================
    
    def toggle_wifi(self) -> CommandResult:
        """Toggle WiFi on/off."""
        return self.execute_command(
            'networksetup -getairportpower en0 | grep On && networksetup -setairportpower en0 off || networksetup -setairportpower en0 on'
        )
    
    def turn_wifi_on(self) -> CommandResult:
        """Turn WiFi on."""
        return self.execute_command('networksetup -setairportpower en0 on')
    
    def turn_wifi_off(self) -> CommandResult:
        """Turn WiFi off."""
        return self.execute_command('networksetup -setairportpower en0 off')
    
    def get_current_wifi(self) -> CommandResult:
        """Get current WiFi network name."""
        return self.execute_command(
            '/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -I | grep " SSID" | cut -d: -f2 | tr -d " "'
        )
    
    def list_wifi_networks(self) -> CommandResult:
        """List available WiFi networks."""
        return self.execute_command(
            '/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -s'
        )
    
    def connect_wifi(self, network_name: str, password: str = None) -> CommandResult:
        """Connect to a WiFi network."""
        if password:
            return self.execute_command(
                f'networksetup -setairportnetwork en0 "{network_name}" "{password}"'
            )
        return self.execute_command(
            f'networksetup -setairportnetwork en0 "{network_name}"'
        )
    
    # =================================================================
    # POWER & SLEEP
    # =================================================================
    
    def shutdown(self, force: bool = False) -> CommandResult:
        """Shutdown the Mac."""
        if force:
            return self.execute_command('sudo shutdown -h now')
        return self.run_applescript(
            'tell application "System Events" to shut down'
        )
    
    def restart(self, force: bool = False) -> CommandResult:
        """Restart the Mac."""
        if force:
            return self.execute_command('sudo shutdown -r now')
        return self.run_applescript(
            'tell application "System Events" to restart'
        )
    
    def sleep(self) -> CommandResult:
        """Put the Mac to sleep."""
        return self.run_applescript(
            'tell application "System Events" to sleep'
        )
    
    def logout(self) -> CommandResult:
        """Log out current user."""
        return self.run_applescript(
            'tell application "System Events" to log out'
        )
    
    def lock_screen(self) -> CommandResult:
        """Lock the screen."""
        return self.run_applescript('''
            tell application "System Events" to keystroke "q" using {control down, command down}
        ''')
    
    def screensaver(self) -> CommandResult:
        """Start screensaver."""
        return self.execute_command('open -a /System/Library/CoreServices/ScreenSaverEngine.app')
    
    # =================================================================
    # ACCESSIBILITY
    # =================================================================
    
    def toggle_voiceover(self) -> CommandResult:
        """Toggle VoiceOver (Cmd+F5)."""
        return self.keystroke_with_modifier('', ['command'])
        # F5 = key code 96
        return self.run_applescript(
            'tell application "System Events" to key code 96 using command down'
        )
    
    def toggle_zoom(self) -> CommandResult:
        """Toggle Zoom (Option+Cmd+8)."""
        return self.keystroke_with_modifier('8', ['command', 'option'])
    
    def zoom_in_accessibility(self) -> CommandResult:
        """Accessibility Zoom In (Option+Cmd+=)."""
        return self.keystroke_with_modifier('=', ['command', 'option'])
    
    def zoom_out_accessibility(self) -> CommandResult:
        """Accessibility Zoom Out (Option+Cmd+-)."""
        return self.keystroke_with_modifier('-', ['command', 'option'])
    
    def invert_colors(self) -> CommandResult:
        """Invert Colors (Control+Option+Cmd+8)."""
        return self.keystroke_with_modifier('8', ['command', 'option', 'control'])
    
    # =================================================================
    # SYSTEM PREFERENCES / SETTINGS
    # =================================================================
    
    def open_system_preferences(self, pane: str = None) -> CommandResult:
        """Open System Preferences/Settings, optionally to a specific pane."""
        if pane:
            pane_ids = {
                'general': 'com.apple.preference.general',
                'appearance': 'com.apple.preference.general',
                'desktop': 'com.apple.preference.desktopscreeneffect',
                'dock': 'com.apple.preference.dock',
                'security': 'com.apple.preference.security',
                'spotlight': 'com.apple.preference.spotlight',
                'language': 'com.apple.preference.langreg',
                'date': 'com.apple.preference.datetime',
                'keyboard': 'com.apple.preference.keyboard',
                'mouse': 'com.apple.preference.mouse',
                'trackpad': 'com.apple.preference.trackpad',
                'displays': 'com.apple.preference.displays',
                'sound': 'com.apple.preference.sound',
                'printers': 'com.apple.preference.printfax',
                'battery': 'com.apple.preference.battery',
                'bluetooth': 'com.apple.preferences.Bluetooth',
                'network': 'com.apple.preference.network',
                'users': 'com.apple.preferences.users',
                'notifications': 'com.apple.preference.notifications',
                'accessibility': 'com.apple.preference.universalaccess',
                'siri': 'com.apple.preference.speech',
            }
            pane_id = pane_ids.get(pane.lower(), pane)
            return self.run_applescript(f'''
                tell application "System Preferences"
                    activate
                    reveal pane id "{pane_id}"
                end tell
            ''')
        return self.execute_command('open -a "System Preferences"')
    
    # =================================================================
    # SCREEN RECORDING & SCREENSHOTS
    # =================================================================
    
    def screenshot_fullscreen(self, file_path: str = None) -> CommandResult:
        """Take fullscreen screenshot."""
        if file_path:
            return self.execute_command(f'screencapture "{file_path}"')
        return self.keystroke_with_modifier('3', ['command', 'shift'])
    
    def screenshot_selection(self, file_path: str = None) -> CommandResult:
        """Take screenshot of selection."""
        if file_path:
            return self.execute_command(f'screencapture -i "{file_path}"')
        return self.keystroke_with_modifier('4', ['command', 'shift'])
    
    def screenshot_window(self, file_path: str = None) -> CommandResult:
        """Take screenshot of window."""
        if file_path:
            return self.execute_command(f'screencapture -w "{file_path}"')
        return self.keystroke_with_modifier('4', ['command', 'shift'])
    
    def screenshot_to_clipboard(self) -> CommandResult:
        """Take screenshot to clipboard (Cmd+Shift+Control+3)."""
        return self.keystroke_with_modifier('3', ['command', 'shift', 'control'])
    
    def open_screenshot_tool(self) -> CommandResult:
        """Open Screenshot tool (Cmd+Shift+5)."""
        return self.keystroke_with_modifier('5', ['command', 'shift'])
    
    def start_screen_recording(self) -> CommandResult:
        """Start screen recording using Screenshot tool."""
        return self.keystroke_with_modifier('5', ['command', 'shift'])
    
    # =================================================================
    # DATE & TIME
    # =================================================================
    
    def get_date(self) -> CommandResult:
        """Get current date."""
        return self.execute_command('date "+%Y-%m-%d"')
    
    def get_time(self) -> CommandResult:
        """Get current time."""
        return self.execute_command('date "+%H:%M:%S"')
    
    def get_datetime(self) -> CommandResult:
        """Get current date and time."""
        return self.execute_command('date "+%Y-%m-%d %H:%M:%S"')
    
    def get_timezone(self) -> CommandResult:
        """Get current timezone."""
        return self.execute_command('date +%Z')
    
    def get_uptime(self) -> CommandResult:
        """Get system uptime."""
        return self.execute_command('uptime')
    
    # =================================================================
    # USER & ACCOUNT
    # =================================================================
    
    def get_current_user(self) -> CommandResult:
        """Get current username."""
        return self.execute_command('whoami')
    
    def get_home_directory(self) -> CommandResult:
        """Get home directory path."""
        return self.execute_command('echo $HOME')
    
    def get_hostname(self) -> CommandResult:
        """Get computer hostname."""
        return self.execute_command('hostname')
    
    # =================================================================
    # BROWSER CONTROL
    # =================================================================
    
    def open_safari(self, url: str = None) -> CommandResult:
        """Open Safari, optionally to a URL."""
        if url:
            return self.execute_command(f'open -a Safari "{url}"')
        return self.execute_command('open -a Safari')
    
    def open_chrome(self, url: str = None) -> CommandResult:
        """Open Chrome, optionally to a URL."""
        if url:
            return self.execute_command(f'open -a "Google Chrome" "{url}"')
        return self.execute_command('open -a "Google Chrome"')
    
    def open_firefox(self, url: str = None) -> CommandResult:
        """Open Firefox, optionally to a URL."""
        if url:
            return self.execute_command(f'open -a Firefox "{url}"')
        return self.execute_command('open -a Firefox')
    
    def new_browser_tab(self) -> CommandResult:
        """Open new browser tab (Cmd+T)."""
        return self.keystroke_with_modifier('t', ['command'])
    
    def close_browser_tab(self) -> CommandResult:
        """Close current browser tab (Cmd+W)."""
        return self.keystroke_with_modifier('w', ['command'])
    
    def navigate_back(self) -> CommandResult:
        """Navigate back in browser (Cmd+[)."""
        return self.keystroke_with_modifier('[', ['command'])
    
    def navigate_forward(self) -> CommandResult:
        """Navigate forward in browser (Cmd+])."""
        return self.keystroke_with_modifier(']', ['command'])
    
    def open_developer_tools(self) -> CommandResult:
        """Open Developer Tools (Cmd+Option+I)."""
        return self.keystroke_with_modifier('i', ['command', 'option'])
    
    # =================================================================
    # VERSION CONTROL (GIT)
    # =================================================================
    
    def git_status(self, path: str = ".") -> CommandResult:
        """Get git status."""
        return self.execute_command(f'cd "{path}" && git status')
    
    def git_log(self, path: str = ".", count: int = 10) -> CommandResult:
        """Get recent git commits."""
        return self.execute_command(f'cd "{path}" && git log --oneline -n {count}')
    
    def git_branch(self, path: str = ".") -> CommandResult:
        """Get git branches."""
        return self.execute_command(f'cd "{path}" && git branch -a')
    
    def git_diff(self, path: str = ".") -> CommandResult:
        """Get git diff."""
        return self.execute_command(f'cd "{path}" && git diff')
    
    def git_pull(self, path: str = ".") -> CommandResult:
        """Git pull."""
        return self.execute_command(f'cd "{path}" && git pull')
    
    def git_push(self, path: str = ".") -> CommandResult:
        """Git push."""
        return self.execute_command(f'cd "{path}" && git push')
    
    # =================================================================
    # TEXT MANIPULATION
    # =================================================================
    
    def type_text(self, text: str, delay: float = 0) -> CommandResult:
        """Type text character by character."""
        if delay > 0:
            return self.run_applescript(f'''
                tell application "System Events"
                    repeat with c in characters of "{text}"
                        keystroke c
                        delay {delay}
                    end repeat
                end tell
            ''')
        return self.run_applescript(f'''
            tell application "System Events" to keystroke "{text}"
        ''')
    
    def type_with_paste(self, text: str) -> CommandResult:
        """Type text using clipboard paste (for special characters)."""
        # Save current clipboard
        self.set_clipboard(text)
        return self.paste()
    
    # =================================================================
    # MOUSE CONTROL (requires cliclick - brew install cliclick)
    # =================================================================
    
    def mouse_click(self, x: int, y: int) -> CommandResult:
        """Click at coordinates (requires cliclick)."""
        return self.execute_command(f'cliclick c:{x},{y}')
    
    def mouse_double_click(self, x: int, y: int) -> CommandResult:
        """Double-click at coordinates (requires cliclick)."""
        return self.execute_command(f'cliclick dc:{x},{y}')
    
    def mouse_right_click(self, x: int, y: int) -> CommandResult:
        """Right-click at coordinates (requires cliclick)."""
        return self.execute_command(f'cliclick rc:{x},{y}')
    
    def mouse_move(self, x: int, y: int) -> CommandResult:
        """Move mouse to coordinates (requires cliclick)."""
        return self.execute_command(f'cliclick m:{x},{y}')
    
    def mouse_drag(self, x1: int, y1: int, x2: int, y2: int) -> CommandResult:
        """Drag from one point to another (requires cliclick)."""
        return self.execute_command(f'cliclick dd:{x1},{y1} du:{x2},{y2}')
    
    def get_mouse_position(self) -> CommandResult:
        """Get current mouse position (requires cliclick)."""
        return self.execute_command('cliclick p')
    
    # =================================================================
    # APPLICATION-SPECIFIC COMMANDS
    # =================================================================
    
    def open_vscode(self, path: str = None) -> CommandResult:
        """Open VS Code."""
        if path:
            return self.execute_command(f'code "{path}"')
        return self.execute_command('open -a "Visual Studio Code"')
    
    def open_xcode(self, path: str = None) -> CommandResult:
        """Open Xcode."""
        if path:
            return self.execute_command(f'open -a Xcode "{path}"')
        return self.execute_command('open -a Xcode')
    
    def open_notes(self) -> CommandResult:
        """Open Notes app."""
        return self.execute_command('open -a Notes')
    
    def open_reminders(self) -> CommandResult:
        """Open Reminders app."""
        return self.execute_command('open -a Reminders')
    
    def open_calendar(self) -> CommandResult:
        """Open Calendar app."""
        return self.execute_command('open -a Calendar')
    
    def open_messages(self) -> CommandResult:
        """Open Messages app."""
        return self.execute_command('open -a Messages')
    
    def open_music(self) -> CommandResult:
        """Open Music app."""
        return self.execute_command('open -a Music')
    
    def open_photos(self) -> CommandResult:
        """Open Photos app."""
        return self.execute_command('open -a Photos')
    
    def open_preview(self, file_path: str = None) -> CommandResult:
        """Open Preview app."""
        if file_path:
            return self.execute_command(f'open -a Preview "{file_path}"')
        return self.execute_command('open -a Preview')
    
    # =================================================================
    # MUSIC CONTROL
    # =================================================================
    
    def music_play_pause(self) -> CommandResult:
        """Toggle play/pause in Music app."""
        return self.run_applescript(
            'tell application "Music" to playpause'
        )
    
    def music_next_track(self) -> CommandResult:
        """Skip to next track in Music app."""
        return self.run_applescript(
            'tell application "Music" to next track'
        )
    
    def music_previous_track(self) -> CommandResult:
        """Go to previous track in Music app."""
        return self.run_applescript(
            'tell application "Music" to previous track'
        )
    
    def music_get_current_track(self) -> CommandResult:
        """Get current track info from Music app."""
        return self.run_applescript('''
            tell application "Music"
                set currentTrack to current track
                set trackName to name of currentTrack
                set artistName to artist of currentTrack
                return trackName & " by " & artistName
            end tell
        ''')
    
    def music_set_volume(self, level: int) -> CommandResult:
        """Set Music app volume (0-100)."""
        level = max(0, min(100, level))
        return self.run_applescript(f'tell application "Music" to set sound volume to {level}')
    
    # =================================================================
    # MEDIA KEYS
    # =================================================================
    
    def media_play_pause(self) -> CommandResult:
        """Press Media Play/Pause key."""
        return self.execute_command(
            'osascript -e "tell application \"System Events\" to key code 49"'
        )
    
    def media_volume_up(self) -> CommandResult:
        """Press Volume Up key."""
        return self.execute_command(
            'osascript -e "set volume output volume ((output volume of (get volume settings)) + 10)"'
        )
    
    def media_volume_down(self) -> CommandResult:
        """Press Volume Down key."""
        return self.execute_command(
            'osascript -e "set volume output volume ((output volume of (get volume settings)) - 10)"'
        )
    
    def brightness_up(self) -> CommandResult:
        """Increase brightness."""
        return self.run_applescript(
            'tell application "System Events" to key code 144'
        )
    
    def brightness_down(self) -> CommandResult:
        """Decrease brightness."""
        return self.run_applescript(
            'tell application "System Events" to key code 145'
        )
    
    # =================================================================
    # SIRI
    # =================================================================
    
    def activate_siri(self) -> CommandResult:
        """Activate Siri."""
        return self.run_applescript(
            'tell application "System Events" to tell the front menu bar of process "SystemUIServer" to click (first menu bar item whose description is "Siri")'
        )
    
    # =================================================================
    # DO NOT DISTURB
    # =================================================================
    
    def toggle_do_not_disturb(self) -> CommandResult:
        """Toggle Do Not Disturb."""
        return self.run_applescript('''
            tell application "System Events"
                tell application process "ControlCenter"
                    tell menu bar item "Control Center" of menu bar 1
                        click
                    end tell
                end tell
                delay 0.5
                click checkbox "Focus" of group 1 of group 1 of window "Control Center" of application process "ControlCenter"
            end tell
        ''')


# Singleton instance
_mac_command_service: Optional[MacCommandService] = None


def get_mac_command_service() -> MacCommandService:
    """Get or create the Mac command service singleton."""
    global _mac_command_service
    if _mac_command_service is None:
        _mac_command_service = MacCommandService()
    return _mac_command_service
