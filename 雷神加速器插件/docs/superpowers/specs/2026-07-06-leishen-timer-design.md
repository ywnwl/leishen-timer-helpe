# Leishen Timer Tray Helper Design

## Goal

Build a small Windows tray helper for Leishen Accelerator. The helper lets the user choose a countdown from the tray menu, then automatically pauses Leishen usage time when the countdown ends. It also attempts the same pause action during shutdown, logoff, or helper exit as a backup.

## User Workflow

1. User starts the helper.
2. A tray icon appears in the Windows notification area.
3. Right-clicking the tray icon shows:
   - Pause now
   - Pause after 30 minutes
   - Pause after 1 hour
   - Pause after 2 hours
   - Cancel timer
   - Exit
4. Selecting a timer starts a countdown.
5. When the timer expires, the helper activates the Leishen window and clicks the red "暂停时长" button near the top right.
6. If the helper cannot confidently find the button, it shows a Windows notification asking the user to pause manually.

## Shutdown And Exit Behavior

The helper registers for Windows session ending events. When Windows is logging off, restarting, shutting down, or when the helper exits, it attempts one pause action before closing.

This is a best-effort safeguard. Windows can terminate apps quickly during shutdown, so the timer-based pause remains the primary reliable path.

## Pause Automation Strategy

The first implementation will use visual detection:

1. Find a running Leishen-related process or window.
2. Bring the Leishen main window to the foreground.
3. Take a screenshot of the window area.
4. Search the upper-right area for a red button matching the "暂停时长" control.
5. Click the center of the matched button.

This avoids relying on fixed screen coordinates. If Leishen changes its UI, the detection rules can be adjusted without changing the tray workflow.

## Components

### Tray App

Owns the tray icon, tray menu, current timer state, and user notifications.

### Timer Service

Tracks the selected countdown and triggers the pause action once.

### Leishen Controller

Finds and activates the Leishen window, captures the relevant screen area, detects the pause button, and clicks it.

### Shutdown Hook

Listens for Windows session ending and helper exit events, then calls the Leishen Controller once.

## Error Handling

- If Leishen is not running, show a notification and do nothing else.
- If the window cannot be activated, show a notification.
- If the pause button cannot be detected, show a notification.
- If a click is attempted, show a success notification after the action is sent.

## Technology Choice

Use Python for the first version because it is fast to build, easy to package on Windows, and has mature libraries for tray icons, window control, screenshots, and image matching.

Likely libraries:

- `pystray` for the tray icon.
- `Pillow` for icon and screenshot image handling.
- `pywin32` for Windows window/session integration.
- `opencv-python` or color/shape matching for finding the red pause button.
- `pyinstaller` as an optional packaging step if a standalone `.exe` is desired.

## Non-Goals

- No Leishen account handling.
- No traffic or game acceleration configuration.
- No cloud sync.
- No hidden background behavior without a visible tray icon.
- No forced process killing, because that may fail to pause billable time correctly.

## Verification

Manual verification on the user's Windows machine:

1. Start Leishen and confirm the "暂停时长" button is visible.
2. Start the helper and choose "Pause now".
3. Confirm Leishen receives the pause click.
4. Start a short test timer and confirm it triggers once.
5. Test Cancel timer.
6. Test exiting the helper while Leishen is active.

Automated verification where practical:

- Unit test timer state transitions.
- Unit test button detection against saved screenshots.
