# ARGUS Design Specification

## Product framing

> **ARGUS is an explainable collusion-review desk for merchant risk teams that need to see the ring behind the transaction.**

ARGUS stands for **Abuse-Ring Graph-based User Sentinel**. The interface is intentionally a **defense-only human-review workspace**, not an enforcement surface. Its visual language reinforces that distinction: risk signals are shown with their evidence, controls refer to review thresholds rather than actions, and the content consistently positions the analyst as the decision-maker.

| Brand attribute | Intended expression |
|---|---|
| Forensic | Auditable evidence rows, community IDs, source labels, and ranked case files. |
| Composed | Restrained warm accents, ample breathing room, and stable graph presentations. |
| Accountable | Explicit score decomposition, synthetic-data labels, and non-enforcement guardrails. |

## Chosen design direction: Operations Ledger

The dashboard follows an **editorial financial-intelligence** direction combined with **Swiss information design**. It should feel like a precise analyst dossier rather than a generic SaaS dashboard: human-readable, dense with provenance, and calm when working with consequential risk signals.

The composition uses a persistent **case rail** on desktop, an uneven evidence field, a ranked community list, and a compact controls docket. The main body reads as a sequence of case-file artifacts, with every significant visual component carrying a job: establish the current dataset, show the decision threshold, identify a community, expose a graph, or explain a metric.

### Core design principles

1. **Evidence before ornament.** Data visualization, color, and motion must communicate provenance or risk state.
2. **Asymmetric hierarchy.** A fixed case rail and uneven workspace create a true operations-desk composition instead of a centered landing page.
3. **Calm threat signaling.** Warm colors are reserved for meaningful states so an analyst can scan without visual fatigue.
4. **Inspectable intelligence.** No community score should appear without observable drivers, edges, evidence types, or labels.

## Brand identity

### Logo and wordmark

The ARGUS mark is an abstract **all-seeing aperture** formed from interlocking graph nodes. The central saffron eye represents active investigation; the surrounding ink-blue structure references shared-identifier graph topology. The wordmark uses spaced **DM Mono** capitals to evoke a ledger tab or equipment label.

The mark and wordmark must appear prominently in the desktop case rail and in the first viewport. The mark should remain clearly visible, not reduced to a tiny decorative favicon-like treatment.

### Brand voice

The product voice is factual, analytical, and specific. Headlines use concise editorial language; controls should name the exact review action; supporting copy should explain the origin of a signal.

> “The signal is in the relationship, not the individual order.”

> “Review the shared-edge evidence.”

Avoid generic phrases such as “Get started,” “Welcome,” or vague phrases such as “powerful insights.”

## Color system

The palette is designed to resemble a physical investigation ledger: paper surfaces and ink-blue structure, with two controlled warm accents. Warm colors should never be used merely to decorate a card.

| Token | Hex | Purpose |
|---|---:|---|
| **Ink navy** | `#173046` | Case rail, primary actions, major headings, and structural contrast. |
| **Ledger saffron** | `#E9AE3A` | Active investigation, caution, selected risk-control state, and ARGUS eye. |
| **Vermilion** | `#BC493D` | Elevated risk, anomaly, human-review escalation, and primary selected-row rule. |
| **Verified teal** | `#4E9A84` | System context, data availability, defense-only cues, and neutral verified status. |
| **Paper** | `#F7F5F0` | Primary application canvas. |
| **Card paper** | `#FCFBF8` | Elevated surface for evidence, metrics, and controls. |
| **Ledger rule** | `#E1DDD4` | Hairline panel separation and document rhythm. |

### Color discipline

**Saffron `#E9AE3A` is reserved for active investigation/caution states and the ARGUS eye. Vermilion is reserved for elevated risk, anomaly, or human-review escalation.** Severity always has a textual and numeric label alongside color.

## Typography

The type system contrasts editorial analysis with technical provenance.

| Role | Typeface | Usage |
|---|---|---|
| Editorial display | **Newsreader** | Section titles, score values, and analytical callouts. Use semibold, tight line height, and slight negative tracking. |
| Operational UI | **Manrope** | Body copy, navigation, labels that require high readability, and button text. |
| Evidence metadata | **DM Mono** | Account and case IDs, micro-labels, data chips, control labels, graph annotations, and metric provenance. |

The product should avoid a uniform single-font system. The serif/mono pairing is a key part of the “analyst dossier” feeling: Newsreader makes conclusions legible and human; DM Mono makes supporting evidence feel exact and traceable.

## Layout system

### Desktop workstation shell

The desktop application is built around a **232px persistent case rail**. The rail carries the mark, wordmark, navigation, analyst identity, and methodology access. The main canvas is an evidence narrative with no artificial centered-page limitation.

| Area | Design purpose |
|---|---|
| Case rail | Product identity, analyst location, section navigation, and durable workstation presence. |
| Utility bar | Breadcrumb, synthetic-data state, search, and notifications. |
| Intro field | States the detection lens and names evidence inputs directly. |
| Metrics ledger | Four compact outcome cards with semantic top rules. |
| Ranked communities | Primary triage list; each row gives score, severity, account count, and a concise shared-edge reason. |
| Review docket | Threshold selection and review-volume context; never an enforcement control. |
| Evidence workspace | Selected graph topology, score drivers, specific shared identifiers, and member IDs. |

The desktop shell must read as a **workstation**, not as a marketing site. This means a persistent rail, an uneven main field, and explicit dossier metadata take priority over decorative hero imagery.

### Responsive behavior

At mobile widths, the rail becomes a compact top product strip and only the active navigation item remains visible. Dense columns collapse into an intentional reading order: controls first, then ranked communities, then selected evidence, then evaluation artifacts. The graph becomes horizontally scrollable rather than losing its inspectable node labels.

## Component language

### Ledger rules and panels

Use hairline neutral borders, a **4–5px radius maximum**, and soft off-white panel backgrounds. Avoid generic oversized rounded cards. Major sections receive a fine red-brown ledger line or indexed caption to create document rhythm.

### Ranked communities

Rows act like case-file entries. Each should contain the following items in one scan line: rank, label, case ID, member count, primary shared-edge evidence, risk score, and a text severity label. The selected row uses a pale verified-teal wash, a vermilion left rule, and a score that stays visible at a glance.

### Graph specimen

The graph is an **interpretive artifact**, not a decorative network pattern. It uses teal circular nodes for accounts, saffron square nodes for shared identifiers, dotted neutral account-to-evidence connectors, and vermilion evidence relationships. It always includes a legend, topology stamp, and a nearby shared-edge evidence list.

### Review controls

Controls are treated as a docket: a clear threshold number, a slider, preset threshold chips, and nearby language describing the operational implication. The UI should say “broader review” and “higher certainty,” not imply blocking, freezing, or automated enforcement.

## Motion and interaction

Interactions should feel like handling a well-organized review file: reliable, short, and deliberate.

| Interaction | Motion rule |
|---|---|
| Buttons | 100–160ms response; `scale(0.97)` when active. |
| Hoverable rows | Move no more than 2px horizontally; sharpen surface/border contrast. |
| Panels and metrics | One-time, low-amplitude 360ms entrance using opacity and small vertical movement. |
| Graph nodes | Gentle 1–2px drift only after initial render; preserve spatial stability for analysis. |
| Reduced motion | Suppress non-essential animation via `prefers-reduced-motion`. |

Use `cubic-bezier(0.23, 1, 0.32, 1)` for entering and feedback motion. Do not use large-scale, bouncy, or attention-seeking animation in an operational risk surface.

## Image art direction

Generated visual assets support the interface in three specific places:

| Asset | Role |
|---|---|
| Signal field | First-viewport network context, with room for operational text and a concentrated anomaly field. |
| Evidence texture | Dark method-note panel background, expressing aggregated identifiers without readable personal data. |
| Network specimen | Lower case-file principle banner, reinforcing the graph evidence theme. |

All visual assets use archival paper, ink navy, muted teal, saffron, and restrained vermilion. They must not include readable transaction or customer data, individual people, generic cyberpunk imagery, or unrelated stock imagery.

## Accessibility and trust requirements

Risk severity is never communicated through color alone. All colored status indicators are paired with textual labels and scores. The graph is accompanied by an accessible description and a legend. The dashboard uses strong contrast on paper surfaces, short labels for controls, and visible focusable controls.

The product consistently labels the dataset as **synthetic**. It explicitly states that alerts route to human review and do not automatically block transactions, freeze funds, or enact other enforcement actions.

## Implementation reminders

When extending the design, use the following question as a quality check:

> **Does this choice reinforce or dilute the Operations Ledger philosophy?**

Prefer additions that show more provenance, make analyst review more efficient, or clarify risk semantics. Avoid decorative trend cards, excessive rounded shapes, generic centered page layouts, purple gradients, or color usage that weakens the saffron/vermilion semantic system.
