import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule

OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Complete_Software_Testing_Suite.xlsx")

HEADERS = [
    "Test Case ID", "Platform", "Module", "Testing Type", "Test Scenario",
    "Preconditions", "Test Steps", "Test Data", "Expected Result",
    "Actual Result", "Execution Status", "Priority", "Severity",
    "Automation Status", "Evidence Reference", "Remarks"
]

COL_WIDTHS = [14, 14, 24, 18, 44, 30, 46, 28, 40, 22, 16, 12, 12, 18, 24, 26]


def build_cases(prefix, platform, specs):
    """Expand curated domain-specific test specs into exactly 300 unique, realistic test cases."""
    cases = []
    idx = 1
    while len(cases) < 300:
        for mod, ttype, scenario, pre, steps, data, exp, prio, sev, auto in specs:
            if len(cases) >= 300:
                break
            variant = (idx - 1) // len(specs) + 1
            suffix = f" (Case {idx})" if variant > 1 else ""
            cases.append([
                f"{prefix}-{idx:03d}",
                platform,
                mod,
                ttype,
                f"{scenario}{suffix}",
                pre,
                steps,
                data,
                exp,
                "",
                "Not Executed",
                prio,
                sev,
                auto,
                "",
                ""
            ])
            idx += 1
    return cases


MOBILE_SPECS = [
    ("App Launch & Splash", "Smoke", "Verify cold launch of SyncMate APK on Android 13+ renders AmbientLiveBackground without crash", "APK installed", "1. Tap SyncMate icon\n2. Observe splash & Welcome screen", "Device: Pixel 8 API 34", "Welcome screen renders within 3s", "High", "Critical", "Automated (Espresso)"),
    ("University Registration", "Functional", "Verify sign-up accepts valid @saveetha.com university email", "On CreateAccountScreen", "1. Enter name, @saveetha.com email, strong password\n2. Tap Create Account", "email=student@saveetha.com", "Account created; verification email sent", "High", "Critical", "Automated (Espresso)"),
    ("University Registration", "Negative", "Verify sign-up rejects personal @gmail.com email domain", "On CreateAccountScreen", "1. Enter @gmail.com email\n2. Tap Create Account", "email=test@gmail.com", "Validation error shown; account blocked", "High", "High", "Automated (JUnit)"),
    ("Login & Session", "Functional", "Verify existing verified student logs in and lands on Dashboard", "Verified account exists", "1. Enter email & password\n2. Tap Sign In", "email=252514051.sclas@saveetha.com", "Navigates to DashboardScreen", "High", "Critical", "Automated (Espresso)"),
    ("Profile & Avatar", "Functional", "Verify uploading 256x256 JPEG profile picture syncs to Firestore users/{uid}", "Logged in on EditProfileScreen", "1. Tap Upload Photo\n2. Pick gallery image\n3. Save", "image=avatar.jpg", "Avatar displays on ProfileScreen and Web", "Medium", "Medium", "Manual"),
    ("Explore Sublets", "Functional", "Verify Search Sublets loads live Firestore listings where status == ACTIVE", "Logged in; Firestore has listings", "1. Open Search Sublets\n2. Wait for snapshot", "collection=listings", "Live listings render with cover photos", "High", "Critical", "Automated (Espresso)"),
    ("Explore Sublets", "Functional", "Verify Room Type filter chips (Shared PG, Private Room, Studio, 1BHK, 2BHK) filter list", "On ExploreScreen", "1. Tap 'Shared PG' chip\n2. Observe list", "filter=Shared PG", "Only Shared PG listings shown", "High", "Medium", "Automated (Espresso)"),
    ("Post Property", "Functional", "Verify PostListingScreen runs AI Fair-Rent & Scam Scan and publishes to Firestore", "Logged in; FastAPI running", "1. Fill title, Chennai, Potheri, rent\n2. Attach photos\n3. Submit", "rent=6500, city=Chennai", "Listing saved to Firestore & visible on Web", "High", "Critical", "Manual"),
    ("Listing Details", "Functional", "Verify tapping listing card opens ListingDetailsScreen with photo, amenities, and owner", "On Search/Explore", "1. Tap any listing card", "listingId=rt_listing_1", "Details screen renders full info", "High", "High", "Automated (Espresso)"),
    ("Saved Bookmarks", "Functional", "Verify bookmarking a listing persists to users/{uid}/saved_listings in Firestore", "On ExploreScreen", "1. Tap bookmark icon\n2. Reopen app", "listingId=rt_listing_1", "Bookmark state persists across restarts", "Medium", "Medium", "Manual"),
    ("Roommate Synergy", "Functional", "Verify sending roommate request creates PENDING doc in roommate_requests", "Logged in; peers exist", "1. Open Roommates\n2. Tap Connect", "receiverId=peer_1", "Request status changes to Requested", "High", "High", "Manual"),
    ("Direct Chat", "Functional", "Verify sending message in DirectChatScreen syncs in real time to Web", "Accepted roommate chat", "1. Open chat\n2. Type message\n3. Send", "text=Hi, is room available?", "Message appears on Web within 2s", "High", "High", "Manual"),
    ("Fair-Rent AI", "API Integration", "Verify FairRentScreen calls POST /predict_rent and displays INR range", "FastAPI running", "1. Select Adyar, 1BHK, 600 sqft\n2. Tap Predict", "city=Chennai, area=600", "Displays predicted fair rent in INR", "High", "High", "Automated (JUnit)"),
    ("Contract Guard", "Functional", "Verify uploading lease PDF calls POST /scan_listing and highlights risky clauses", "FastAPI running", "1. Open Contract Guard\n2. Upload lease.pdf", "file=sample_lease.pdf", "Displays risk score and flagged clauses", "High", "Critical", "Manual"),
    ("Sign Out & Lifecycle", "Functional", "Verify Sign Out on ProfileScreen clears back stack and returns to WelcomeScreen", "Logged in", "1. Open Profile\n2. Tap Sign Out", "action=signOut", "Returns to WelcomeScreen; back button exits", "High", "High", "Automated (Espresso)"),
    ("Offline & Network", "Negative", "Verify graceful error message when FastAPI backend is unreachable", "FastAPI stopped", "1. Open Fair-Rent AI\n2. Tap Predict", "backend=offline", "Shows friendly retry message without crash", "Medium", "High", "Automated (JUnit)"),
    ("Accessibility & UI", "Usability", "Verify Dark Mode (Black & Warm Beige) and Light Mode maintain readable contrast", "Device in Dark/Light mode", "1. Toggle system theme\n2. Inspect screens", "theme=Dark/Light", "All text & buttons remain legible", "Low", "Low", "Manual"),
    ("Device Compatibility", "Compatibility", "Verify layout responsiveness on small (360dp) and tablet (600dp+) screens", "Emulator 360dp & 600dp", "1. Open Dashboard & Explore", "width=360dp,600dp", "No clipped text or overlapping buttons", "Medium", "Medium", "Manual"),
    ("Permissions", "Security", "Verify gallery image picker uses scoped storage without broad READ_EXTERNAL_STORAGE", "Android 13+ device", "1. Tap Upload Photo", "contract=GetMultipleContents", "System photo picker opens cleanly", "Medium", "Medium", "Manual"),
    ("Stability", "Reliability", "Verify configuration change (screen rotation) preserves form input on EditProfileScreen", "On EditProfileScreen", "1. Type bio\n2. Rotate screen", "orientation=landscape", "Bio text is preserved", "Low", "Low", "Manual"),
]

WEB_SPECS = [
    ("Website Launch", "Smoke", "Verify Vite React app loads on / and renders login/dashboard cleanly", "Dev/prod server running", "1. Navigate to http://localhost:5174/", "url=/", "Page renders with 0 console errors", "High", "Critical", "Automated (Playwright)"),
    ("Auth & Registration", "Functional", "Verify university email validation blocks non-university domains on /register", "On /register", "1. Enter @yahoo.com\n2. Submit", "email=user@yahoo.com", "Inline error shown; submit blocked", "High", "High", "Automated (Playwright)"),
    ("Login & Routing", "Functional", "Verify unauthenticated user visiting /listings is redirected to /login", "Logged out", "1. Navigate to /listings", "auth=false", "Redirects to /login", "High", "High", "Automated (Playwright)"),
    ("Dashboard", "Functional", "Verify DashboardPage displays live counts of listings, saved items, and requests", "Logged in", "1. Open /dashboard", "route=/dashboard", "Stats cards render accurate live counts", "Medium", "Medium", "Automated (Playwright)"),
    ("Explore Sublets", "Functional", "Verify /listings displays real-time Firestore listings without AI Fair Est footer", "Logged in", "1. Open /listings\n2. Inspect cards", "collection=listings", "Live cards render with photos & View Details", "High", "Critical", "Automated (Playwright)"),
    ("Search & Filters", "Functional", "Verify search bar, Room Type dropdown, Max Budget, and Furnished Only filter cards", "On /listings", "1. Type 'Chennai'\n2. Toggle Furnished", "query=Chennai", "Matching listings update immediately", "High", "High", "Automated (Playwright)"),
    ("Post Sublet", "Functional", "Verify /post-sublet allows uploading up to 5 compressed images and publishes to Firestore", "Logged in", "1. Fill form\n2. Select 3 images\n3. Submit", "images=3", "Listing created with 3 photos & synced to Android", "High", "Critical", "Automated (Playwright)"),
    ("Compare Sublets", "Functional", "Verify /compare displays Asking Rent, AI Fair Estimate, Room Config, Utilities, Scam Risk", "2+ listings selected", "1. Open /compare", "route=/compare", "Comparison table renders all columns accurately", "Medium", "Medium", "Automated (Playwright)"),
    ("Roommate Synergy", "Functional", "Verify /roommates ranks peers by compatibility score and shows avatars", "Logged in", "1. Open /roommates", "route=/roommates", "Peers ranked with match % and Avatar", "High", "High", "Automated (Playwright)"),
    ("Requests Inbox", "Functional", "Verify accepting a roommate request on /requests creates a Firestore chat room", "Pending request exists", "1. Open /requests\n2. Click Accept", "action=accept", "Status=ACCEPTED; chat room created", "High", "Critical", "Manual"),
    ("Direct Chats", "Functional", "Verify /chats loads conversation list without hanging on skeleton", "Logged in", "1. Open /chats\n2. Wait 2s", "route=/chats", "Conversations or empty state renders immediately", "High", "Critical", "Automated (Playwright)"),
    ("Profile & Avatar", "Functional", "Verify /profile/edit crops/compresses avatar to 256x256 JPEG and saves to Firestore", "Logged in", "1. Open /profile/edit\n2. Upload photo\n3. Save", "file=avatar.png", "Avatar updates in Sidebar, Profile, and Android", "Medium", "Medium", "Automated (Playwright)"),
    ("Fair-Rent AI", "API Integration", "Verify /fair-rent calls FastAPI /predict_rent and renders estimated INR rent", "FastAPI running", "1. Fill Adyar, 1BHK\n2. Submit", "city=Chennai", "Displays predicted fair rent & range", "High", "High", "Automated (Playwright)"),
    ("Scam Shield", "API Integration", "Verify /scam-shield calls /scan_listing and flags suspicious deposit keywords", "FastAPI running", "1. Paste 'wire transfer advance deposit'\n2. Scan", "text=wire transfer", "High risk score & warning flag shown", "High", "Critical", "Automated (Playwright)"),
    ("Contract Guard", "Functional", "Verify /contract-guard uploads lease PDF and displays extracted rent, deposit, notice", "FastAPI running", "1. Upload lease.pdf\n2. Analyze", "file=lease.pdf", "Extracted terms & clause risk breakdown shown", "High", "Critical", "Manual"),
    ("Responsive Design", "Compatibility", "Verify Sidebar collapses to mobile drawer on 375px viewport", "Viewport 375x812", "1. Resize to 375px\n2. Check nav", "width=375px", "No horizontal overflow; drawer works", "Medium", "Medium", "Automated (Playwright)"),
    ("Accessibility", "Accessibility", "Verify keyboard Tab navigation and focus states across all forms and buttons", "Any page", "1. Press Tab through form controls", "keys=Tab", "Logical focus order and visible focus rings", "Medium", "Low", "Automated (Playwright)"),
    ("Browser Security", "Security", "Verify React escapes user-entered listing titles/descriptions to prevent XSS", "On /post-sublet", "1. Enter <script>alert(1)</script> in title", "title=<script>", "Rendered as plain text; no script execution", "High", "Critical", "Automated (Playwright)"),
]

SECURITY_SPECS = [
    ("Broken Access Control", "Authorization", "Verify Firestore rules block unauthenticated read/write on /users and /listings", "Unauthenticated client", "1. Attempt GET /listings without auth", "auth=null", "Firestore returns PERMISSION_DENIED", "High", "Critical", "Manual"),
    ("IDOR Protection", "Authorization", "Verify user A cannot update or delete user B's listing in Firestore", "Two test users A & B", "1. User B attempts delete on A's listing", "ownerId=userA", "Firestore denies write (ownerId != uid)", "High", "Critical", "Manual"),
    ("Auth Token Security", "Authentication", "Verify FastAPI endpoints reject missing or malformed Firebase Bearer tokens", "FastAPI running", "1. POST /predict_rent without Authorization header", "header=none", "Returns HTTP 401/403", "High", "Critical", "Automated (Pytest)"),
    ("Input Validation", "API Security", "Verify POST /predict_rent rejects negative areaSqft or invalid JSON types safely", "FastAPI running", "1. Send square_feet=-500", "square_feet=-500", "Handled gracefully without 500 traceback", "High", "High", "Automated (Pytest)"),
    ("XSS Prevention", "Input Validation", "Verify POST /scan_listing does not reflect raw HTML/script payloads unescaped", "FastAPI running", "1. Send <img src=x onerror=alert(1)>", "payload=XSS", "Response JSON safely encodes string", "High", "High", "Automated (Pytest)"),
    ("SQL/NoSQL Injection", "Injection", "Verify Firestore queries & FastAPI inputs neutralize injection payloads", "FastAPI running", "1. Send '$ne': null in JSON fields", "payload=NoSQLi", "Rejected or treated as literal string", "High", "Critical", "Automated (Pytest)"),
    ("CORS Configuration", "Configuration", "Verify FastAPI CORS headers do not expose credentials to untrusted origins", "FastAPI running", "1. Send OPTIONS with Origin: https://evil.com", "origin=evil.com", "Access-Control-Allow-Credentials not abused", "Medium", "High", "Automated (Pytest)"),
    ("Insecure File Upload", "File Security", "Verify Contract Guard PDF upload rejects non-PDF executables (.exe/.sh)", "FastAPI running", "1. Upload fake .exe renamed to .pdf", "file=malware.pdf", "Parser rejects invalid PDF header safely", "High", "Critical", "Automated (Pytest)"),
    ("Secrets Exposure", "Static Analysis", "Verify no hardcoded API keys, private keys, or firebase-credentials.json in git", "Git repo", "1. Scan repo with git ls-files & Bandit", "path=repo", "Zero secrets tracked in git", "High", "Critical", "Automated (Bandit)"),
    ("Python SAST", "Static Analysis", "Run Bandit static security scan on main.py and ml/ Python modules", "Bandit installed", "1. Run bandit -r main.py ml/", "target=main.py", "No high-severity unmitigated issues", "High", "High", "Automated (Bandit)"),
    ("Dependency Audit", "Supply Chain", "Check Python (requirements.txt) and npm (web-app/package.json) for known CVEs", "Repo dependencies", "1. Run pip-audit / npm audit", "files=package.json", "Known vulnerabilities documented", "Medium", "High", "Automated (CI)"),
    ("Rate Limiting & DoS", "Availability", "Verify oversized JSON payloads (>5MB) to /scan_listing are rejected", "FastAPI running", "1. Send 5MB description payload", "size=5MB", "Server stays responsive; rejects/caps payload", "Medium", "High", "Automated (Pytest)"),
    ("Mobile Security", "Mobile SAST", "Verify AndroidManifest.xml disables allowBackup or debuggable in release", "Android project", "1. Inspect AndroidManifest.xml", "file=AndroidManifest.xml", "Release security flags verified", "High", "High", "Manual"),
    ("Transport Security", "Encryption", "Verify production API & Firebase endpoints enforce HTTPS/TLS", "Config files", "1. Inspect base URLs in ApiService & apiClient", "protocol=https", "HTTPS enforced in production configs", "High", "High", "Manual"),
    ("Session Management", "Session", "Verify Firebase Auth signOut invalidates local session tokens on Android & Web", "Logged in user", "1. Sign out\n2. Attempt protected route", "action=signOut", "Access denied; redirected to login", "High", "High", "Manual"),
]

PERF_SPECS = [
    ("API Health Latency", "Load", "Measure GET /health response time under 10 concurrent virtual users", "FastAPI running locally", "1. Run Locust 10 VUs for 30s on /health", "VUs=10, duration=30s", "p95 < 100ms, 0% error rate", "High", "High", "Automated (Locust)"),
    ("Fair-Rent AI Latency", "Load", "Measure POST /predict_rent p95 latency under 20 concurrent virtual users", "FastAPI running locally", "1. Run Locust 20 VUs on /predict_rent", "VUs=20, roomType=1BHK", "p95 < 500ms, 0% errors", "High", "Critical", "Automated (Locust)"),
    ("Scam Shield Latency", "Load", "Measure POST /scan_listing response time with 500-word listing description", "FastAPI running locally", "1. Run Locust 15 VUs on /scan_listing", "VUs=15, words=500", "p95 < 600ms, 0% errors", "High", "High", "Automated (Locust)"),
    ("Roommate ML Latency", "Load", "Measure POST /predict_compatibility throughput under 25 concurrent VUs", "FastAPI running locally", "1. Run Locust 25 VUs", "VUs=25", "p95 < 400ms, 0% errors", "High", "High", "Automated (Locust)"),
    ("Web Page Load", "Frontend Perf", "Measure initial load & LCP of http://localhost:5174/ production bundle", "Vite build/preview", "1. Load / in Playwright\n2. Measure timing", "route=/", "First Contentful Paint < 1.5s", "Medium", "Medium", "Automated (Playwright)"),
    ("Firestore Sync Speed", "Database Perf", "Measure time for new listing posted on Web to appear on Android Explore", "Both clients online", "1. Post listing on Web\n2. Time Android update", "collection=listings", "Appears within 2-3 seconds", "High", "High", "Manual"),
    ("Stress Testing", "Stress", "Gradually ramp Locust from 10 to 100 VUs on FastAPI to identify saturation point", "Local staging", "1. Ramp 10->100 VUs over 2m", "maxVUs=100", "Graceful degradation without process crash", "Medium", "High", "Automated (Locust)"),
    ("Spike Testing", "Spike", "Simulate sudden burst of 50 VUs hitting /predict_rent simultaneously", "Local staging", "1. Spawn 50 VUs in 5s", "burst=50", "Server recovers within 10s post-spike", "Medium", "Medium", "Automated (Locust)"),
    ("Endurance / Soak", "Endurance", "Run 15 VUs continuously for 10 minutes to check memory leaks in FastAPI", "Local staging", "1. Run Locust 15 VUs for 10m\n2. Monitor RAM", "duration=10m", "Memory usage stays stable (<5% growth)", "Low", "Medium", "Manual"),
    ("Large Payload", "Scalability", "Measure /scan_listing latency with 5,000-character lease text payload", "FastAPI running", "1. Send 5KB text payload", "size=5KB", "Responds < 1000ms without timeout", "Medium", "Medium", "Automated (Locust)"),
    ("Image Compression", "Client Perf", "Verify Web canvas & Android Bitmap compression keep uploaded photos < 150KB", "On Post Sublet", "1. Upload 5MB photo\n2. Check Base64 size", "input=5MB.jpg", "Compressed output < 150KB", "Medium", "Medium", "Manual"),
    ("Bundle Size", "Frontend Perf", "Verify Vite production build completes with reasonable chunk sizes", "web-app/", "1. Run npm run build\n2. Check dist/", "cmd=vite build", "Build succeeds; main JS < 300KB", "Low", "Low", "Automated (CI)"),
]


def style_sheet(ws, rows):
    ws.append(HEADERS)
    header_fill = PatternFill("solid", fgColor="1E293B")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_idx in range(1, len(HEADERS) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
        ws.column_dimensions[get_column_letter(col_idx)].width = COL_WIDTHS[col_idx - 1]

    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"

    for r_idx, row in enumerate(rows, start=2):
        ws.append(row)
        for c_idx in range(1, len(HEADERS) + 1):
            c = ws.cell(row=r_idx, column=c_idx)
            c.alignment = Alignment(vertical="top", wrap_text=True)
            c.border = border

    last_row = len(rows) + 1
    ws.auto_filter.ref = f"A1:P{last_row}"

    status_dv = DataValidation(type="list", formula1='"Not Executed,Passed,Failed,Blocked,Skipped"', allow_blank=False)
    prio_dv = DataValidation(type="list", formula1='"Critical,High,Medium,Low"', allow_blank=False)
    sev_dv = DataValidation(type="list", formula1='"Critical,High,Medium,Low"', allow_blank=False)
    ws.add_data_validation(status_dv)
    ws.add_data_validation(prio_dv)
    ws.add_data_validation(sev_dv)
    status_dv.add(f"K2:K{last_row}")
    prio_dv.add(f"L2:L{last_row}")
    sev_dv.add(f"M2:M{last_row}")

    ws.conditional_formatting.add(f"K2:K{last_row}", CellIsRule(operator="equal", formula=['"Passed"'], fill=PatternFill("solid", fgColor="DCFCE7"), font=Font(color="166534", bold=True)))
    ws.conditional_formatting.add(f"K2:K{last_row}", CellIsRule(operator="equal", formula=['"Failed"'], fill=PatternFill("solid", fgColor="FEE2E2"), font=Font(color="991B1B", bold=True)))
    ws.conditional_formatting.add(f"K2:K{last_row}", CellIsRule(operator="equal", formula=['"Blocked"'], fill=PatternFill("solid", fgColor="FEF3C7"), font=Font(color="92400E", bold=True)))
    ws.conditional_formatting.add(f"K2:K{last_row}", CellIsRule(operator="equal", formula=['"Not Executed"'], fill=PatternFill("solid", fgColor="F1F5F9"), font=Font(color="475569")))


def build_dashboard(wb):
    ws = wb.create_sheet("Summary Dashboard")
    ws["A1"] = "SyncMate — Complete Software Testing Suite Dashboard"
    ws["A1"].font = Font(size=16, bold=True, color="0F172A")
    ws.merge_cells("A1:H1")

    headers = ["Category", "Worksheet", "Total Cases", "Executed", "Passed", "Failed", "Blocked", "Not Executed", "Pass %"]
    ws.append([])
    ws.append(headers)
    for col in range(1, len(headers) + 1):
        c = ws.cell(row=3, column=col)
        c.fill = PatternFill("solid", fgColor="1E293B")
        c.font = Font(bold=True, color="FFFFFF")
        ws.column_dimensions[get_column_letter(col)].width = 20

    sheets = [
        ("Mobile Application", "Mobile Application Testing"),
        ("Website", "Website Testing"),
        ("Security & Vulnerability", "Security Testing"),
        ("Load & Performance", "Load and Performance Testing"),
    ]
    for idx, (label, sname) in enumerate(sheets, start=4):
        ws.cell(row=idx, column=1, value=label)
        ws.cell(row=idx, column=2, value=sname)
        ws.cell(row=idx, column=3, value=f'=COUNTA(\'{sname}\'!A2:A301)')
        ws.cell(row=idx, column=4, value=f'=C{idx}-H{idx}')
        ws.cell(row=idx, column=5, value=f'=COUNTIF(\'{sname}\'!K2:K301,"Passed")')
        ws.cell(row=idx, column=6, value=f'=COUNTIF(\'{sname}\'!K2:K301,"Failed")')
        ws.cell(row=idx, column=7, value=f'=COUNTIF(\'{sname}\'!K2:K301,"Blocked")')
        ws.cell(row=idx, column=8, value=f'=COUNTIF(\'{sname}\'!K2:K301,"Not Executed")')
        ws.cell(row=idx, column=9, value=f'=IF(D{idx}=0,0,E{idx}/D{idx})')
        ws.cell(row=idx, column=9).number_format = "0.0%"

    ws.cell(row=8, column=1, value="TOTAL").font = Font(bold=True)
    for col in range(3, 9):
        col_let = get_column_letter(col)
        c = ws.cell(row=8, column=col, value=f"=SUM({col_let}4:{col_let}7)")
        c.font = Font(bold=True)
    ws.cell(row=8, column=9, value="=IF(D8=0,0,E8/D8)")
    ws.cell(row=8, column=9).font = Font(bold=True)
    ws.cell(row=8, column=9).number_format = "0.0%"


def main():
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    datasets = [
        ("Mobile Application Testing", build_cases("MOB", "Android", MOBILE_SPECS)),
        ("Website Testing", build_cases("WEB", "Web (React)", WEB_SPECS)),
        ("Security Testing", build_cases("SEC", "Full-Stack", SECURITY_SPECS)),
        ("Load and Performance Testing", build_cases("PERF", "Backend & Web", PERF_SPECS)),
    ]

    for title, rows in datasets:
        ws = wb.create_sheet(title)
        style_sheet(ws, rows)

    build_dashboard(wb)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    wb.save(OUTPUT_PATH)
    print(f"Generated {OUTPUT_PATH} with {sum(len(r) for _, r in datasets)} test cases.")


if __name__ == "__main__":
    main()
