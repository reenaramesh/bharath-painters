# Wage register repair

The recently added Expo wage-register screen now compiles and renders through Contractor → More → All tools → Wage Register. Existing verified-contractor and employee-menu access checks are retained.

Changes:

- Removed conflicting style declarations and fixed month-navigation styles, accessible icon buttons and loading-state props.
- Added the wage-register endpoint and demo mapping. The generic record-list hook skips this aggregate screen, avoiding a duplicate request and invalid list parsing.
- Cleared old-month data during loading/error and ignored responses after a month/account change or unmount. Retry remains explicit.
- Displayed monthly/weekly salary units correctly. Related painter overtime types match existing API fields; unsupported theme colors and an absent base-earning field were corrected.
- Added a git-ignored mobile `.env.local` targeting local backend port 8000, plus the two explicit localhost/127.0.0.1 port-8081 CORS origins. Existing production configuration is retained.

Verification:

- Mobile typecheck passes.
- All 58 mobile tests pass, including the new wage endpoint and permission regressions. The endpoint test failed before the mapping fix.
- Expo web export passes with a cleared Metro cache. The exported bundle was checked to use the local API target.
- Real Chromium exercised the exported frontend with synthetic API responses: login/menu navigation, one aggregate fetch, current-month boundary, month changes, failure/retry, no stale totals and correct salary units. Five screenshots at 360/390/430/768/1440 have no horizontal overflow; the phone screenshot was visually inspected. No JavaScript errors occurred. No real login or business mutation was performed by this browser test.
- A separate read-only invocation of the local wage-register API returned 200 with employee and total sections. The live unauthenticated endpoint returns 401 and permits the expected localhost:8081 origin.

Evidence is under ignored `output/workflow-connections/`: `mobile-wage-register-typecheck.log`, `mobile-wage-register-tests.log`, `wage-mobile-export.log`, `wage-register-browser.log`, and `wage-register-*.png`. Reusable browser check: `qa/wage_register_frontend_check.py`.

Automatic approval review rejected starting the Expo server, stating “blocked by policy.” The server was not started by this repair. Run from the project root:

```powershell
cd mobile
npm run web -- --port 8081 --clear
```

Keep backend port 8000 running, sign in with a verified contractor account, then open More → Wage Register, or `/module/wage-register` after login. Clearing Metro cache is necessary when changing the public API target.
