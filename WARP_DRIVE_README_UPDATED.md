# Warping Process (Deft-Aligned)
**A layered framework for AI-assisted development with consistent standards and workflows.**

Legend (from RFC2119): !=MUST, ~=SHOULD, ≉=SHOULD NOT, ⊗=MUST NOT, ?=MAY.

## 🎯 What is Warping?
Warping is a structured approach to working with AI coding assistants (particularly Warp AI) that provides:
- **Consistent coding standards** across languages and projects
- **Reproducible workflows** via task-based automation
- **Self-improving guidelines** that evolve with your team
- **Hierarchical rule precedence** from general to project-specific

## 📚 The Layers
Warping uses a layered architecture where more specific rules override general ones:

```
user.md          ← Highest precedence (personal preferences)
  ↓
project.md       ← Project-specific rules and workflows
  ↓
python.md        ← Language-specific standards
go.md
  ↓
taskfile.md      ← Tool-specific guidelines
  ↓
main.md          ← General AI guidelines and agent behavior
  ↓
specification.md ← Lowest precedence (project requirements)
```

## 🧪 Testing Standards (MANDATORY)

### Universal Requirements
- **! Achieve ≥85% coverage** (overall + per-module/package/file)
- **! Include ≥50 fuzzing tests** per input point
- **~ Have integration tests** for critical paths/workflows
- **! Test all code paths:** normal, edge cases, error conditions
- **! Run `task check`** before every commit
- **⊗ NEVER say done** if tests haven't been written, run, and PASSED
- **⊗ NEVER implement code without tests**
- **⊗ NEVER claim "done" before running test:coverage**

### Test-First Development (MANDATORY)
- **! Implementation is INCOMPLETE** until tests written AND `task test:coverage` passes
- **! New functions/classes MUST** have corresponding tests in same commit
- **! Modified functions MUST** update existing tests to maintain coverage
- **! Run `task test:coverage`** after ANY code change to verify ≥85% maintained
- **! If coverage drops** below threshold, implementation is INCOMPLETE
- **~ Write tests for edge cases,** not just happy paths

### Coverage Thresholds (MANDATORY)
- **! ≥85% lines**
- **! ≥85% functions/methods**
- **! ≥85% branches**
- **! ≥85% statements**

## 💡 Key Principles

### Task-Centric Workflow with Taskfile
**Why Taskfile?**
Warping uses [Taskfile](https://taskfile.dev) as the universal task runner:
1. **Makefiles are outdated**: Make syntax is arcane, portability is poor
2. **Polyglot simplicity**: One consistent interface across Python, Go, Node, etc.
3. **Better than script sprawl**: Discoverability (`task --list`), documentation, composition
4. **Modern features**: File watching, incremental builds, proper error handling

**Usage:**
```bash
task --list        # See available tasks
task check         # Pre-commit checks (MUST run before commit)
task test:coverage # Run coverage (MUST be ≥85%)
task dev           # Start dev environment
```

### Quality First (MANDATORY)
- **! ≥85% test coverage** (overall + per-module)
- **! Always run `task check`** before commits
- **! Run linting, formatting, type checking**
- **⊗ Never claim checks passed** without running them
- **! Implementation INCOMPLETE** until tests pass

### Spec-Driven Development (SDD)
Before writing any code, use an AI-assisted specification process:

**The Process:**
1. **Start with make-spec.md**: A prompt template for creating specifications
2. **AI Interview**: AI asks focused questions to clarify edge cases, architecture, dependencies
3. **Generate SPECIFICATION.md**: Comprehensive spec with phases, tasks, dependencies
4. **Multi-Agent Development**: Clear dependencies enable parallel work

**Why SDD?**
- Clarity before coding (catch design issues early)
- Parallelization (clear dependencies enable concurrent work)
- Scope management (complete spec prevents scope creep)
- AI-friendly (structured specs help AI agents stay aligned)

### Convention Over Configuration
- **! Use Conventional Commits** for all commits
- **~ Use hyphens in filenames,** not underscores
- **! Keep secrets in `secrets/` directory**
- **! Keep docs in `docs/`,** not project root

### Safety and Reversibility
- **⊗ Never force-push** without permission
- **! Assume production impact** unless stated
- **~ Prefer small, reversible changes**
- **! Call out risks explicitly**

## 🐍 Language Standards

### Python
- Testing: **pytest, ≥85% coverage** (MANDATORY)
- Style: **ruff, black, isort** (PEP 8)
- Types: **mypy strict mode**
- Docs: **PEP 257 docstrings**
- **! Run `task test:coverage`** to verify ≥85%

### Go
- Testing: **Testify, ≥85% coverage** (MANDATORY)
- Docs: **go.dev/doc/comment**
- Patterns: **table-driven tests, interface design**
- **! Run `task test:coverage`** to verify ≥85%

### TypeScript
- Testing: **Vitest/Jest, ≥85% coverage** (MANDATORY)
- Style: **ESLint, Prettier**
- Types: **strict mode**
- **! Run `task test:coverage`** to verify ≥85%

## 📖 Example Workflows

### Starting a New Python Project
1. AI reads: `main.md` → `python.md` → `taskfile.md`
2. AI sets up: **pytest, ruff, black, mypy, Taskfile**
3. AI configures: **≥85% coverage** (MANDATORY), PEP standards
4. You customize: `project.md` with project specifics
5. **! Write tests FIRST** before any implementation

### Working on an Existing Project
1. AI reads: `user.md` → `project.md` → language file → `main.md`
2. AI follows: Language-specific standards with **≥85% coverage**
3. **! AI runs `task check`** before suggesting changes
4. **! AI writes tests** before/with implementation
5. **! AI runs `task test:coverage`** to verify ≥85%

### Code Review Session
1. AI references quality standards from language file
2. **! AI runs `task quality` and `task test:coverage`**
3. AI checks Conventional Commits compliance
4. **! AI verifies ≥85% coverage maintained**
5. AI suggests improvements → adds to `suggestions.md`

## 🔗 Integration with Warp AI

The warping process is designed for Warp AI's rule system:
1. **Upload to Warp Drive**: Keep main.md and relevant files in Warp Drive
2. **Create Warp Rules**: Reference warping files in your Warp rules
3. **Project-Specific Rules**: Add `AGENTS.md` in project root: `See deft/main.md`
4. **Automatic Context**: Warp AI loads rules automatically when working in your projects

## 🧠 Learning & Memory

### **lessons.md**
Codified learnings from repeated corrections. AI can update this autonomously when discovering better approaches.

### **ideas.md**
New concepts and future directions noticed during development.

### **suggestions.md**
AI-generated improvement suggestions for your projects.

## 📝 Anti-Patterns (FORBIDDEN)

- **⊗ Skip tests to meet deadlines**
- **⊗ Test only happy paths** (edge cases critical)
- **⊗ Implement code without tests**
- **⊗ Claim "done" before running test:coverage**
- **⊗ Ignore coverage drops below 85%**
- **⊗ Commit failing tests**
- **⊗ Force-push without permission**
- **⊗ Claim checks passed without running them**

## 🎓 Philosophy

Warping embodies:
- **Correctness over convenience**: Optimize for long-term quality
- **Standards over flexibility**: Consistent patterns across projects
- **Test-first over feature-first**: ≥85% coverage is MANDATORY
- **Evolution over perfection**: Continuously improve through learning
- **Clarity over cleverness**: Direct, explicit, maintainable code

---

**Next Steps**: 
1. Read full Deft guidelines in your project's `deft/` directory
2. Customize `user.md` with your preferences
3. **! Remember: ≥85% coverage is MANDATORY, not optional**
4. **! Always write tests first or alongside implementation**
5. **! Run `task check` and `task test:coverage` before claiming done**
