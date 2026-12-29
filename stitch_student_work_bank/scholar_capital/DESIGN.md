# Design System Strategy: The Academic Accelerator

## 1. Overview & Creative North Star: "The Digital Curator"
This design system moves away from the "transactional" feel of standard job boards toward a "curated" editorial experience. The Creative North Star is **The Digital Curator**: a philosophy that treats every job listing and student profile as a high-value entry in a premium gallery. 

To break the "template" look, we employ **intentional asymmetry**. Hero sections should feature overlapping elements—such as a job card bleeding into a background container—to create a sense of forward momentum. We replace rigid, boxed-in grids with expansive breathing room and high-contrast typography scales that prioritize information hierarchy over structural lines.

---

## 2. Colors: Tonal Depth & Soul
The palette is rooted in `primary` (#002045) for authority and `secondary` (#006d3c) for prosperity. However, the sophistication lies in the application of the Material-inspired tiers.

### The "No-Line" Rule
**Explicit Instruction:** 1px solid borders are prohibited for sectioning content. Boundaries must be defined solely through background color shifts. 
*   *Implementation:* A `surface-container-low` (#f0f3ff) section sitting on a `surface` (#f9f9ff) background creates a sophisticated, "borderless" transition that feels modern and high-end.

### Surface Hierarchy & Nesting
Treat the UI as a series of physical layers. 
*   **Level 0 (Base):** `surface` (#f9f9ff)
*   **Level 1 (Sectioning):** `surface-container-low` (#f0f3ff)
*   **Level 2 (Cards/Content):** `surface-container-lowest` (#ffffff)
By nesting a `lowest` card inside a `low` container, you achieve a natural "lift" without a single line of CSS border.

### The "Glass & Gradient" Rule
To inject "soul" into the marketplace:
*   **Glassmorphism:** For floating navigation or filtering bars, use `surface` at 80% opacity with a `backdrop-blur` of 20px. 
*   **Signature Textures:** Main CTAs and Hero backgrounds should utilize a subtle linear gradient from `primary` (#002045) to `primary-container` (#1a365d). This creates a velvet-like depth that flat hex codes cannot replicate.

---

## 3. Typography: Editorial Authority
We utilize a dual-font pairing to distinguish between "Action" and "Story."

*   **Display & Headlines (Manrope):** Chosen for its geometric precision and modern "tech-forward" personality. Use `display-lg` (3.5rem) for student success metrics and `headline-md` (1.75rem) for job titles to command attention.
*   **Body & Labels (Inter):** The workhorse. Inter provides maximum readability at small scales for job descriptions (`body-md`) and metadata (`label-sm`).

**Hierarchy Principle:** Use `on-surface-variant` (#43474e) for secondary body text to ensure the `primary` headlines pop with editorial weight.

---

## 4. Elevation & Depth: Tonal Layering
Traditional "drop shadows" are often a sign of lazy design. We achieve depth through the **Layering Principle**.

*   **Ambient Shadows:** When an element must float (e.g., a "Quick Apply" fab), use an extra-diffused shadow: `box-shadow: 0 20px 40px rgba(0, 27, 60, 0.06)`. Notice the shadow is a tinted version of `on-surface` (#001b3c), not pure black.
*   **The "Ghost Border" Fallback:** If a layout requires a container edge for accessibility, use the `outline-variant` (#c4c6cf) at **15% opacity**. It should be felt, not seen.
*   **Glassmorphism:** Use semi-transparent `surface-container-highest` (#d6e3ff) for hover states on cards to create a "frosted glass" interaction that feels tactile.

---

## 5. Components

### Buttons: High-Contrast Interaction
*   **Primary:** Gradient of `primary` to `primary_container`. Text: `on-primary`. Radius: `xl` (1.5rem).
*   **Secondary:** Solid `secondary` (#006d3c). Represents "Growth/Income." Use exclusively for "Hire" or "Apply" actions.
*   **Tertiary:** No background, `primary` text. Use for "Save for Later" or "Cancel."

### Cards: The Listing Unit
*   **Listing Card:** Background: `surface-container-lowest` (#ffffff). No border. Radius: `lg` (1rem). 
*   **Interaction:** On hover, shift background to `surface-bright` and apply the Ambient Shadow.
*   **Content Separation:** Use vertical white space (24px) instead of divider lines between the job title and the company logo.

### Status Badges (Chips)
*   **Active/Open:** Background: `secondary-container` (#85f6ad), Text: `on-secondary-container` (#00723f).
*   **Filled/Closed:** Background: `surface-variant`, Text: `on-surface-variant`.
*   **Shape:** `full` (9999px) for a soft, approachable "pill" look.

### Input Fields
*   **Style:** Background `surface-container-low`, no border.
*   **Focus State:** 2px solid `primary_fixed` (#d6e3ff). The transition should feel like the field is "filling with light."

---

## 6. Do's and Don'ts

### Do:
*   **Do** use asymmetrical margins. A job description can be offset to the right while the company logo sits "hanging" in the left margin.
*   **Do** use `secondary_fixed` (#88f9b0) for success states to reinforce the "Income/Growth" brand pillar.
*   **Do** leverage large `display-sm` type for numbers (e.g., "$25/hr") to make them hero elements.

### Don't:
*   **Don't** use 100% black (#000000) for text. Always use `on-surface` (#001b3c) to maintain the "Deep Blue" brand soul.
*   **Don't** use standard `0.5rem` (8px) gaps for everything. Use exaggerated spacing (32px, 48px, 64px) to separate major content groups.
*   **Don't** use dividers or lines to separate list items. Use a background color toggle (Zebra striping) or simply increased padding.