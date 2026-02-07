# Product Requirements Document: PiTracker

**Generated**: 2026-02-05
**Status**: Ready for AI Interview

## Initial Input

**Project Description**: I'm a hobbyist and run serveral Raspberry Pi's in several locations.  I need to be able to track what raspberry pis are running at each location and what is runnign on each reaspberry pi.

**I want to build PiTracker that has the following features:**
1. MUST be able to manually add raspberyy pi to list
2. MUST be able to edit/delete raspberry pi from list
3. MUST support multiple locations and a All grouping
4. SHOULD be able to discover raspbery pis on local network
5. SHOULD be able to scan a pi on a list and determine what is running there
6. MUST be able to edit what is runnign on each pi manually
---

# Specification Generation

Agent workflow for creating project specifications via structured interview.

Legend (from RFC2119): !=MUST, ~=SHOULD, ≉=SHOULD NOT, ⊗=MUST NOT, ?=MAY.

## Input Template

```
I want to build PiTracker that has the following features:
1. [feature]
2. [feature]
...
N. [feature]
```

## Interview Process

- ~ Use Claude AskInterviewQuestion when available (emulate it if not available)
- ! If Input Template fields are empty: ask overview, then features, then details
- ! Ask **ONE** focused, non-trivial question per step
- ⊗ ask more than one question per step; or try to sneak-in "also" questions
- ~ Provide numbered answer options when appropriate
- ! Include "other" option for custom/unknown responses
- ! make it clear which option you feel is RECOMMENDED
- ! when you are done, append to the end of this file all questions asked and answers given.

**Question Areas:**

- ! Missing decisions (language, framework, deployment)
- ! Edge cases (errors, boundaries, failure modes)
- ! Implementation details (architecture, patterns, libraries)
- ! Requirements (performance, security, scalability)
- ! UX/constraints (users, timeline, compatibility)
- ! Tradeoffs (simplicity vs features, speed vs safety)

**Completion:**

- ! Continue until little ambiguity remains
- ! Ensure spec is comprehensive enough to implement

## Output Generation

- ! Generate as SPECIFICATION.md
- ! follow all relevant deft guidelines
- ! use RFC2119 MUST, SHOULD, MAY, SHOULD NOT, MUST NOT wording
- ! Break into phases, subphases, tasks
- ! end of each phase/subphase must implement and run testing until it passes
- ! Mark all dependencies explicitly: "Phase 2 (depends on: Phase 1)"
- ! Design for parallel work (multiple agents)
- ⊗ Write code (specification only)

## Afterwards

- ! let user know to type "implement SPECIFICATION.md" to start implementation

**Structure:**

```markdown
# Project Name

## Overview

## Requirements

## Architecture

## Implementation Plan

### Phase 1: Foundation

#### Subphase 1.1: Setup

- Task 1.1.1: (description, dependencies, acceptance criteria)

#### Subphase 1.2: Core (depends on: 1.1)

### Phase 2: Features (depends on: Phase 1)

## Testing Strategy

## Deployment
```

## Best Practices

- ! Detailed enough to implement without guesswork
- ! Clear scope boundaries (in vs out)
- ! Include rationale for major decisions
- ~ Size tasks for 1-4 hours
- ! Minimize inter-task dependencies
- ! Define clear component interfaces

## Anti-Patterns

- ⊗ Multiple questions at once
- ⊗ Assumptions without clarifying
- ⊗ Vague requirements
- ⊗ Missing dependencies
- ⊗ Sequential tasks that could be parallel

---

## Interview Session - 2026-02-05

### Questions and Answers

**Q1: Technology Stack - Language & Framework**
What language and framework would you like to use for PiTracker?
1. Python + Flask/FastAPI (web-based) - RECOMMENDED
2. Node.js + Express (web-based)
3. Go + Gin (web-based)
4. Python CLI tool
5. Other

**A1:** Option 1 (Python + Flask/FastAPI)

---

**Q2: Deployment Model**
Where will the PiTracker application run?
1. On your local machine (Mac) - RECOMMENDED
2. On one of your Raspberry Pis
3. On a cloud server
4. Multiple deployment options
5. Other

**A2:** Option 4 - target Mac and Raspberry Pi as primary deployment options

---

**Q3: Data Storage**
How should PiTracker store its data?
1. SQLite database - RECOMMENDED
2. PostgreSQL
3. JSON/YAML files
4. MySQL/MariaDB
5. Other

**A3:** Option 1 (SQLite)

---

**Q4: Network Discovery Method**
For the "discover raspberry pis on local network" feature, how should PiTracker identify Pis?
1. mDNS/Zeroconf (Avahi/Bonjour) - RECOMMENDED
2. Nmap scan
3. ARP scan + MAC vendor lookup
4. Combination approach
5. Other

**A4:** Option 4 - use options 1, 2, and 3 (combination of mDNS, nmap, and ARP)

---

**Q5: Pi Scanning Method**
For the "scan a pi and determine what is running there" feature, how should PiTracker connect to and scan each Pi?
1. SSH-based scanning - RECOMMENDED
2. Lightweight agent on each Pi
3. SSH + optional agent
4. HTTP API only
5. Other

**A5:** Option 1 (SSH-based), with note to plan for lightweight agent as future option

---

**Q6: Service Detection Scope**
When scanning a Pi via SSH to see "what is running," what types of services/processes should PiTracker detect and track?
1. Docker containers only
2. Systemd services only
3. Docker + systemd services - RECOMMENDED
4. All processes
5. Custom/manual specification
6. Other

**A6:** Options 1, 2, and 3 (Docker + systemd), but NOT option 4 (too noisy)

---

**Q7: Location Model**
How should PiTracker handle different locations?
1. Logical grouping only - RECOMMENDED
2. Different physical networks
3. Per-location scanning
4. Hybrid
5. Other

**A7:** Option 2 (Different physical networks)

---

**Q8: Remote Network Access**
How does your setup allow access to Pis at remote locations?
1. Tailscale/ZeroTier VPN - RECOMMENDED
2. WireGuard/OpenVPN
3. SSH port forwarding
4. Direct internet access
5. Manual specification
6. Other

**A8:** Options 1 and 2 (Tailscale/ZeroTier and WireGuard/OpenVPN)

---

**Q9: User Interface Approach**
What type of web interface should PiTracker have?
1. Server-side rendered HTML (Jinja2 templates) - RECOMMENDED
2. Modern SPA (React/Vue)
3. Hybrid (HTMX + templates)
4. Minimal CLI web UI
5. Other

**A9:** Option 2 (Modern SPA with React/Vue)
**Decision:** FastAPI selected as backend framework (better for SPA APIs)

---

**Q10: Frontend Framework**
Which JavaScript framework do you prefer for the SPA?
1. React
2. Vue 3 - RECOMMENDED
3. Svelte
4. No preference
5. Other

**A10:** Option 1 (React)

---

**Q11: Authentication & Security**
Should PiTracker have user authentication/access control?
1. No authentication - RECOMMENDED
2. Simple password protection
3. User accounts
4. API key/token based
5. Other

**A11:** Option 1 (No authentication), with note that it may be added later

---

**Q12: SSH Credential Management**
How should PiTracker store and use SSH credentials?
1. SSH key-based (from file system) - RECOMMENDED
2. Store credentials in database
3. Prompt each time
4. Per-Pi configuration
5. Other

**A12:** Option 1 (SSH key-based from file system)

---

**Q13: Network Discovery Behavior**
How should the "discover Pis" feature work across multiple networks?
1. Scan all accessible networks
2. Per-location manual scan
3. Location-aware automatic
4. Single network scan - RECOMMENDED
5. Other

**A13:** Option 4 (Single network scan, user manually assigns discovered Pis to locations)

---

**Q14: Offline/Unreachable Pi Handling**
How should PiTracker display Pis that are powered off or unreachable?
1. Show with "offline" status - RECOMMENDED
2. Hide offline Pis
3. Warning indicators
4. Configurable per user
5. Other

**A14:** Option 1 (Show with offline status and last known state)

---

**Q15: Status Update Behavior**
How should PiTracker update the status and service information for Pis?
1. Manual refresh only
2. Auto-refresh on page load - RECOMMENDED
3. Background polling
4. Configurable per-Pi
5. Other

**A15:** Option 2 (Auto-refresh on page load)

---

**Q16: Pi Metadata**
What information should PiTracker track and display about each Raspberry Pi?
1. Basic only
2. Standard - RECOMMENDED
3. Detailed
4. Custom fields
5. Minimal + custom
6. Other

**A16:** Option 3 (Detailed - including hardware model, CPU/memory, disk space, temperature)

---

**Q17: Service/Container Metadata**
What information should be tracked for each service?
1. Basic
2. Standard - RECOMMENDED
3. Detailed
4. Custom fields
5. Other

**A17:** Option 2 (Standard - name, status, type, start time, restart count, auto-start)

---

**Q18: Error Handling & Timeouts**
How should PiTracker handle connection failures and timeouts?
1. Short timeouts, fail fast
2. Standard timeouts - RECOMMENDED (15-30 seconds)
3. Long timeouts with retry
4. Configurable per-Pi
5. Other

**A18:** Option 2 (Standard timeouts, 15-30 seconds)

---

**Q19: Dashboard UI Features**
What viewing/filtering capabilities should the Pi dashboard have?
1. Basic list view
2. Filterable list - RECOMMENDED
3. Multiple views
4. Advanced
5. Other

**A19:** Option 2 (Filterable list with location, status filters, and search)

---

**Q20: Data Export & Backup**
Should PiTracker support exporting or backing up your Pi inventory data?
1. No export needed
2. JSON/YAML export - RECOMMENDED
3. CSV export
4. Full backup/restore
5. Other

**A20:** Option 2 (JSON/YAML export)

---

**Q21: Testing Strategy**
What level of testing should be implemented?
1. Manual testing only
2. Basic unit tests - RECOMMENDED
3. Unit + integration tests
4. Comprehensive
5. Other

**A21:** Option 2 (Basic unit tests for core business logic)

---

**Q22: Deployment & Packaging**
How should PiTracker be packaged for deployment?
1. Python virtual environment
2. Docker containers - RECOMMENDED
3. Single executable
4. System packages
5. Hybrid
6. Other

**A22:** Option 1 (Python virtual environment with requirements.txt)

---

### Key Decisions Summary

- **Tech Stack:** Python + FastAPI (backend), React (frontend), SQLite (database)
- **Deployment:** Virtual environment on Mac and Raspberry Pi
- **Discovery:** Multi-method (mDNS + nmap + ARP)
- **Scanning:** SSH-based with future agent support
- **Services:** Docker containers + systemd services
- **Network:** VPN-connected (Tailscale/WireGuard) for remote locations
- **UI:** React SPA with filterable dashboard
- **Security:** No authentication initially, SSH keys from file system
- **Data:** Detailed Pi and service metadata, auto-refresh on page load
- **Export:** JSON/YAML format
- **Testing:** Unit tests for core logic

