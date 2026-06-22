"""Create Pulse project tasks in Odoo from PRD."""
import json
from client import get_client

c = get_client()
c.authenticate()

PROJECT_ID = 9
BACKLOG = 48

tasks = [
    # --- Phase 1: Project Scaffolding ---
    {
        "name": "Bootstrap Next.js 14 project with TypeScript and App Router",
        "description": (
            "Initialize the project using npx create-next-app@latest with:\n"
            "- TypeScript enabled\n"
            "- App Router (not Pages Router)\n"
            "- src/ directory structure\n"
            "- Tailwind CSS included\n"
            "- ESLint enabled\n\n"
            "Verify npm run dev starts on localhost:3000 with no errors.\n"
            "Ensure tsconfig.json has strict mode and path alias @/* mapped to src/*."
        ),
    },
    {
        "name": "Install and configure shadcn/ui with Card and Badge components",
        "description": (
            "Run npx shadcn-ui@latest init to set up shadcn/ui.\n"
            "Add required components: npx shadcn-ui@latest add card badge.\n"
            "Verify components.json is created at project root.\n"
            "Ensure src/components/ui/card.tsx and badge.tsx exist.\n"
            "Confirm Tailwind config is compatible with shadcn/ui CSS variables."
        ),
    },
    {
        "name": "Install runtime dependencies: recharts, lucide-react",
        "description": (
            "Install the following packages:\n"
            "- recharts@2.x — for AreaChart in VelocityChart component\n"
            "- lucide-react — for icon components (Rocket, CircleCheck, Clock4, "
            "DollarSign, Hexagon, FileCode, CircleX, RefreshCw, GitPullRequest)\n\n"
            "Verify no version conflicts. Do NOT install framer-motion or any other "
            "chart/animation library."
        ),
    },
    {
        "name": "Configure Tailwind theme with Pulse colour palette and fonts",
        "description": (
            "Extend tailwind.config.ts theme.extend.colors with the full Pulse palette:\n"
            "- Backgrounds: bg-base (#0A0E1A), bg-surface (#111827), bg-elevated (#1A2236), "
            "bg-border (rgba)\n"
            "- Accents: accent-indigo (#6366F1), accent-cyan (#22D3EE), accent-success (#10B981), "
            "accent-warning (#F59E0B), accent-danger (#EF4444)\n"
            "- Text: text-primary (#F1F5F9), text-secondary (#94A3B8), text-muted (#475569)\n\n"
            "Configure fonts via next/font in layout.tsx: Inter (400/500/600) and "
            "JetBrains_Mono (400/500).\n"
            "Set up globals.css with body base styles using @apply."
        ),
    },
    # --- Phase 2: TDD Test Infrastructure ---
    {
        "name": "Set up Jest + React Testing Library with Next.js config",
        "description": (
            "Install dev dependencies: jest, jest-environment-jsdom, @testing-library/react, "
            "@testing-library/jest-dom, @testing-library/user-event, @types/jest.\n\n"
            "Create jest.config.ts at project root using next/jest with:\n"
            "- testEnvironment: jsdom\n"
            "- setupFilesAfterSetup: ['./src/__tests__/setup.ts']\n"
            "- moduleNameMapper for @/ alias\n\n"
            "Create src/__tests__/setup.ts importing @testing-library/jest-dom.\n"
            "Add test scripts to package.json: 'test': 'jest', 'test:watch': 'jest --watch'.\n"
            "Verify npm run test runs (even with 0 tests)."
        ),
    },
    # --- Phase 3: Mock Data Layer ---
    {
        "name": "Create mockData.ts with all mock data exports",
        "description": (
            "Create src/mockData.ts exporting:\n"
            "- mockStats: StatCardProps[] — 4 stat cards (Tickets Dispatched 247, "
            "Test Pass Rate 98.4%, Eng Hours Saved 1840h, Cost Saved $92,000)\n"
            "- mockVelocityData: VelocityDataPoint[] — 7 data points (Mon-Sun) with "
            "agent/human commit counts\n"
            "- mockTickets: Ticket[] — 7 tickets (TASK-044 through TASK-050) across "
            "dispatched/in_review/done states\n"
            "- mockInitialEvents: ActivityEvent[] — 10 pre-seeded activity events, "
            "descending by timestamp\n"
            "- mockEventPool: Omit<ActivityEvent, 'id'|'timestamp'>[] — 20 events for "
            "setInterval sampling, mix of all 5 types including test_fail for realism\n\n"
            "All shapes must match the TypeScript interfaces defined in component specs."
        ),
    },
    # --- Phase 4: Utility ---
    {
        "name": "Implement animatedCounter utility with useAnimatedCounter hook",
        "description": (
            "Create src/lib/animatedCounter.ts exporting:\n"
            "- easeOutCubic easing function: t => 1 - Math.pow(1 - t, 3)\n"
            "- useAnimatedCounter(targetValue: number, duration?: number) hook that:\n"
            "  - Animates from 0 to targetValue on mount\n"
            "  - Uses requestAnimationFrame (NOT setInterval)\n"
            "  - Default duration: 1800ms\n"
            "  - Returns the current animated value\n\n"
            "This utility is consumed by StatCard for number count-up animation."
        ),
    },
    # --- Phase 5: Components (TDD order) ---
    {
        "name": "[TDD] Write Header tests then implement Header component",
        "description": (
            "TESTS FIRST — Create src/__tests__/Header.test.tsx with 4 tests:\n"
            "1. Renders the Pulse brand name\n"
            "2. Renders active agent count in plural ('3 agents active')\n"
            "3. Uses singular form when count is 1 ('1 agent active')\n"
            "4. Renders a live clock element with data-testid='clock'\n\n"
            "THEN IMPLEMENT — Create src/components/Header/Header.tsx:\n"
            "- Full-width, 64px tall, bg-bg-elevated, border-b border-bg-border\n"
            "- Left: Hexagon icon (lucide-react) in text-accent-indigo + 'Pulse' text\n"
            "- Centre: Live clock (HH:MM:SS · Day DD Mon YYYY), font-mono, updates every 1000ms\n"
            "- Right: Pulse dot (green, animated) + '{n} agent(s) active' with plural logic\n"
            "- Props: { activeAgentCount: number }"
        ),
    },
    {
        "name": "[TDD] Write StatCard tests then implement StatCard component",
        "description": (
            "TESTS FIRST — Create src/__tests__/StatCard.test.tsx with 7 tests:\n"
            "1. Renders the label text\n"
            "2. Renders upward trend indicator for positive trend\n"
            "3. Renders downward trend indicator for negative trend\n"
            "4. Renders unit suffix when provided\n"
            "5. Renders prefix when provided\n"
            "6. Renders the icon component (svg present)\n"
            "7. Animated counter integration\n\n"
            "THEN IMPLEMENT — Create src/components/StatCard/StatCard.tsx:\n"
            "- Uses shadcn/ui Card with hover lift effect\n"
            "- Layout: icon top, animated value (font-mono, text-3xl), label, trend row\n"
            "- Uses useAnimatedCounter hook for value animation\n"
            "- Props: { label, value, unit?, prefix?, trend, icon: LucideIcon, accentColor }\n"
            "- Trend: green up-arrow for positive, red down-arrow for negative"
        ),
    },
    {
        "name": "[TDD] Write VelocityChart tests then implement VelocityChart component",
        "description": (
            "TESTS FIRST — Create src/__tests__/VelocityChart.test.tsx with 4 tests:\n"
            "1. Renders without crashing\n"
            "2. Renders the chart title ('Commit Velocity')\n"
            "3. Renders the Agent legend label\n"
            "4. Renders the Human legend label\n\n"
            "THEN IMPLEMENT — Create src/components/VelocityChart/VelocityChart.tsx:\n"
            "- Uses shadcn/ui Card with custom header (title left, legend right)\n"
            "- recharts ResponsiveContainer > AreaChart with two Area components\n"
            "- Agent area: stroke #6366F1, fill gradient rgba(99,102,241,0.45) to transparent\n"
            "- Human area: stroke #22D3EE, fill gradient rgba(34,211,238,0.2) to transparent\n"
            "- Custom tooltip styled with dark theme\n"
            "- XAxis/YAxis with muted tick colours, no vertical grid lines\n"
            "- Props: { data: VelocityDataPoint[] }"
        ),
    },
    {
        "name": "[TDD] Write ActivityFeed tests then implement ActivityFeed component",
        "description": (
            "TESTS FIRST — Create src/__tests__/ActivityFeed.test.tsx with 7 tests:\n"
            "1. Renders all provided events\n"
            "2. Renders most recent event first\n"
            "3. Renders timestamp for each event\n"
            "4. Renders ticket ID badge when ticketId present\n"
            "5. Does NOT render ticket ID badge when ticketId absent\n"
            "6. Shows empty state ('No activity') when events array is empty\n"
            "7. Renders a list element with correct role\n\n"
            "THEN IMPLEMENT — Create src/components/ActivityFeed/ActivityFeed.tsx:\n"
            "- shadcn/ui Card wrapper with 'Activity' header + live pulse dot\n"
            "- Scrollable ul with custom scrollbar styling\n"
            "- Each li: icon (16px, colour-coded by type) + message + ticketId badge + timestamp\n"
            "- slideUp animation on new items (300ms ease)\n"
            "- Icon mapping: file_write->FileCode, test_pass->CircleCheck(green), "
            "test_fail->CircleX(red), state_change->RefreshCw(warning), pr_opened->GitPullRequest(indigo)\n"
            "- Props: { events: ActivityEvent[] }"
        ),
    },
    {
        "name": "[TDD] Write PipelineBoard tests then implement PipelineBoard component",
        "description": (
            "TESTS FIRST — Create src/__tests__/PipelineBoard.test.tsx with 7 tests:\n"
            "1. Renders all three column headings (Dispatched, In Review, Done)\n"
            "2. Shows correct ticket count per column (via data-testid='column-count')\n"
            "3. Places TASK-044 in Dispatched column only\n"
            "4. Does NOT show TASK-044 in Done column\n"
            "5. Places TASK-045 in In Review column\n"
            "6. Renders both Done tickets in Done column\n"
            "7. Max 4 visible tickets per column\n\n"
            "THEN IMPLEMENT — Create src/components/PipelineBoard/PipelineBoard.tsx:\n"
            "- shadcn/ui Card wrapper with 'Pipeline' header\n"
            "- Three equal-width flex columns with gap-2\n"
            "- Each column: header (label + count Badge) + ticket list (max 4, no scroll)\n"
            "- Column accent colours: dispatched->indigo, in_review->warning, done->success\n"
            "- Ticket card: bg-bg-elevated, border, rounded, ID in mono + title truncated\n"
            "- data-testid: column-dispatched, column-in_review, column-done, column-count\n"
            "- Props: { tickets: Ticket[] }"
        ),
    },
    # --- Phase 6: App Integration ---
    {
        "name": "Implement App page (page.tsx) with state management and event simulation",
        "description": (
            "Create src/app/page.tsx as the root App component:\n"
            "- Import all mock data from mockData.ts\n"
            "- Hold events state via useState, initialised with mockInitialEvents\n"
            "- Run setInterval every 4000ms: pick random event from mockEventPool, "
            "assign new id (Date.now()), set current timestamp (HH:MM:SS), prepend to events. "
            "Cap at 50 items.\n"
            "- Clear interval in useEffect cleanup\n"
            "- Render Header (activeAgentCount=3) and content grid:\n"
            "  - Grid: grid-cols-4, grid-rows-[120px_1fr], gap-3, p-3\n"
            "  - Row 1: 4 StatCards\n"
            "  - Row 2 cols 1-3: VelocityChart (col-span-3)\n"
            "  - Row 2 col 4: ActivityFeed + PipelineBoard stacked (flex col, 50/50)"
        ),
    },
    {
        "name": "Set up layout.tsx with fonts and globals.css with animations",
        "description": (
            "Create src/app/layout.tsx:\n"
            "- Import Inter and JetBrains_Mono from next/font/google\n"
            "- Apply font classes to html/body\n"
            "- Set metadata (title: 'Pulse', description)\n\n"
            "Create src/app/globals.css with:\n"
            "- Body base styles via @apply (font-sans, text-sm, text-text-primary, "
            "bg-bg-base, m-0, overflow-hidden)\n"
            "- @keyframes slideUp: from { opacity:0, translateY(8px) } to { opacity:1, translateY(0) }\n"
            "- @keyframes pulse: box-shadow animation for live indicator (green glow)\n"
            "- Custom scrollbar styles for ActivityFeed"
        ),
    },
    # --- Phase 7: Validation ---
    {
        "name": "Run full acceptance gate: build, type-check, tests, dev server",
        "description": (
            "Execute all 14 acceptance criteria from PRD Section 10:\n"
            "1. npm install exits 0\n"
            "2. npm run build exits 0\n"
            "3. npx tsc --noEmit exits 0, zero 'any' types in component props\n"
            "4. npm run test — 0 failing, all suites green\n"
            "5. npm run dev serves on localhost:3000 with no console errors\n"
            "6. Stat cards visible — 4 cards with correct labels\n"
            "7. Animated counters — numbers count up from 0 on hard refresh\n"
            "8. Live clock — header clock increments in real time\n"
            "9. Activity feed updates — new events appear every ~4 seconds\n"
            "10. Chart renders — AreaChart visible with two distinct coloured areas\n"
            "11. Pipeline board — 3 columns with correct ticket placements\n"
            "12. File structure — all files exist at paths from Section 7\n"
            "13. shadcn/ui components — all interactive UI primitives use shadcn/ui\n"
            "14. Next.js routing — home page renders at / via App Router"
        ),
    },
    {
        "name": "Final review: verify file structure matches PRD Section 7 exactly",
        "description": (
            "Verify the project produces exactly this file tree (no extra top-level dirs):\n\n"
            "pulse/\n"
            "  next.config.js\n"
            "  tailwind.config.ts\n"
            "  tsconfig.json\n"
            "  package.json\n"
            "  postcss.config.js\n"
            "  components.json\n"
            "  src/\n"
            "    app/\n"
            "      layout.tsx\n"
            "      page.tsx\n"
            "      globals.css\n"
            "    lib/\n"
            "      animatedCounter.ts\n"
            "    mockData.ts\n"
            "    components/\n"
            "      ui/ (shadcn generated)\n"
            "      Header/Header.tsx\n"
            "      StatCard/StatCard.tsx\n"
            "      VelocityChart/VelocityChart.tsx\n"
            "      ActivityFeed/ActivityFeed.tsx\n"
            "      PipelineBoard/PipelineBoard.tsx\n"
            "    __tests__/\n"
            "      setup.ts\n"
            "      Header.test.tsx\n"
            "      StatCard.test.tsx\n"
            "      ActivityFeed.test.tsx\n"
            "      VelocityChart.test.tsx\n"
            "      PipelineBoard.test.tsx"
        ),
    },
]

created_ids = []
for t in tasks:
    tid = c.create("project.task", {
        "name": t["name"],
        "description": t["description"],
        "project_id": PROJECT_ID,
        "stage_id": BACKLOG,
    })
    created_ids.append(tid)
    print(f"Task {tid}: {t['name'][:70]}")

print(f"\nTotal tasks created: {len(created_ids)}")
print(f"Task IDs: {created_ids}")
