"""Shared color palette for the Homework Game pages.

Programmer: Sione Daniels (Tkinter baseline).
Revisions: 2026-12-05, shared colors published with the Tkinter release.
Preconditions: pages import the colors they display.
Postconditions: import provides shared hexadecimal color values.
Errors: import performs no file I/O or state changes.
"""

#Page backgrounds
COLOR_BG = "#eef2f7"      # the window's base background, behind every page
COLOR_PANEL = "#ffffff"   # "card" background used for LabelFrames that sit on top of COLOR_BG

#Plain text colors
COLOR_TITLE = "#1f2937"   # default dark text (titles, descriptions, body copy)
COLOR_REQ = "#6b7280"     # muted/secondary text, e.g. "Requires: ..." lines and hints

#Stat label colors, on the always-visible funds/income/reputation bar
COLOR_FUNDS = "#15803d"
COLOR_INCOME = "#1d4ed8"
COLOR_REP = "#7e22ce"

#Button colors -- one per kind of action, so the same color always means the same thing
COLOR_ACCENT = "#2563eb"    # primary actions: Submit Answer, Play, the Games nav button
COLOR_BUY = "#16a34a"       # buying a producer or a one-time upgrade
COLOR_UPGRADE = "#7c3aed"   # buying a tier upgrade, and the Cosmetics nav button
COLOR_BACK = "#6b7280"      # "< Back to Homework" buttons
COLOR_SHOP_BTN = "#d97706"  # the Upgrade Shop nav button and its section header
COLOR_CHEAT = "#dc2626"     # the Cheats page and its buttons (also Delete Save, as a warning color)
COLOR_QUIZ = "#0891b2"      # the quiz page/buttons while a quiz is NOT ready yet
COLOR_QUIZ_READY = "#ea580c"  # the quiz tab icon once a quiz is ready, to grab attention

#Status text colors, used on shop rows to show whether an item can be bought right now
COLOR_LOCKED = "#b91c1c"   # requirement not met yet (or a failed quiz result)
COLOR_OWNED = "#15803d"    # already purchased / maxed out (or a passed quiz result)
COLOR_COST = "#1f2937"     # unlocked and showing its price
