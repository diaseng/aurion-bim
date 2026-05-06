# ABNT Module Matrix

Generated at: `2026-03-22T18:40:00Z`

Generation mode: `sprint52_regeneration`

## Vesta

- `NBR 6492` | severity `high` | technical representation, levels, grids and sheet hierarchy must stay explicit from authoring to documentation
  suggestion: Keep levels, grids, dimensions and view hierarchy visible before publishing sheets.
  affected elements: `levels`, `grids`, `dimensions`, `sheets`, `reference_lines`
  cost impact: Indirect; geometry clarity reduces quantity drift and missing takeoff bindings.
  documentation impact: High; poor representation degrades sheet readability, scale trust and cross-view coordination.
- `NBR 9050` | severity `high` | clear circulation, hosted openings and room access must remain readable during authoring
  suggestion: Review circulation width, hosted door placement and room access before publish.
  affected elements: `walls`, `doors`, `rooms`, `stairs`, `floors`
  cost impact: Medium; accessibility-driven layout changes can alter wall, door, ramp and stair quantities.
  documentation impact: High; accessibility conflicts must surface early in plans, sections and room narratives.
- `NBR 15575` | severity `medium` | wall, roof and envelope authoring should preserve performance-oriented metadata
  suggestion: Tie wall, slab and roof presets to explicit performance notes and material assumptions.
  affected elements: `walls`, `slabs`, `roofs`, `materials`
  cost impact: Medium; envelope specification changes cost composition and regional pricing.
  documentation impact: Medium; performance notes should appear in schedules, legends and technical sheets.

## Structural

- `NBR 6118` | severity `high` | beam-column-slab continuity and pre-sizing assumptions must be explicit
  suggestion: Expose continuity, support conditions and pre-sizing language in summaries and presets.
  affected elements: `beams`, `columns`, `slabs`, `supports`
  cost impact: High; structural continuity and section changes directly alter concrete, steel and formwork cost.
  documentation impact: High; detailing and analysis narratives depend on explicit support logic.
- `NBR 6120` | severity `medium` | load assumptions and tributary areas must remain traceable
  suggestion: Show load summaries and tributary assumptions in engineering-facing output.
  affected elements: `slabs`, `beams`, `load_cases`
  cost impact: Medium; changed loads can reclassify sections and reinforcement quantities.
  documentation impact: Medium; reviewers need readable load context in summaries.
- `NBR 6122` | severity `medium` | foundation presets should stay linked to soil/support narrative
  suggestion: Mark foundation presets as dependent on soil context and support strategy.
  affected elements: `foundations`, `columns`, `supports`
  cost impact: High; foundation choice shifts excavation, concrete, reinforcement and execution cost.
  documentation impact: Medium; foundation notes must remain explicit in detailing packages.

## Electrical

- `NBR 5410` | severity `high` | circuits, cable sizing, breaker selection and voltage-drop hints must stay visible
  suggestion: Expose circuit, breaker and cable hints in UI cards and material lists.
  affected elements: `circuits`, `panels`, `lights`, `outlets`, `cables`
  cost impact: High; cable, breaker and panel selection changes material lists and estimated cost.
  documentation impact: High; panel schedules and electrical notes depend on readable circuit data.
- `NBR 5419` | severity `medium` | SPDA scope and grounding assumptions should be clearly marked as advisory when incomplete
  suggestion: Mark SPDA and grounding output as advisory MVP guidance when the model lacks full engineering context.
  affected elements: `spda`, `grounding`, `roof_points`
  cost impact: Medium; lightning protection adds specialized components and execution scope.
  documentation impact: Medium; caution messaging avoids overclaiming executive readiness.

## Hydraulic

- `NBR 5626` | severity `high` | cold and hot water continuity and pressure hints must remain explicit
  suggestion: Keep pressure availability and branch continuity visible in hydraulic summaries.
  affected elements: `cold_water`, `hot_water`, `fixtures`, `reservoirs`
  cost impact: High; network sizing and equipment decisions change pipe, fitting and reservoir quantities.
  documentation impact: High; continuity and pressure notes are required for readable hydraulic sheets.
- `NBR 8160` | severity `high` | sewage slope, venting and discharge path should be surfaced in plain technical language
  suggestion: Explain positive slope and vent needs directly in the flow output.
  affected elements: `sewage`, `vents`, `branches`, `fixtures`
  cost impact: Medium; vent and slope corrections alter pipe runs and accessory counts.
  documentation impact: High; branch readability is critical for executive review.
- `NBR 10844` | severity `medium` | stormwater assumptions should stay separated from sewage flow
  suggestion: Separate pluvial scope from sewage in summaries, kits and cost narratives.
  affected elements: `pluvial`, `gutters`, `downpipes`
  cost impact: Medium; rainwater branch scope alters materials and drainage accessories.
  documentation impact: Medium; branch separation improves technical legibility.
- `NBR 7198` | severity `medium` | hot-water branches and fixtures should stay independently identifiable
  suggestion: Flag hot-water fixtures and branches independently from cold-water kits.
  affected elements: `hot_water`, `heaters`, `fixtures`
  cost impact: Medium; heated-water systems change pipe classes and equipment count.
  documentation impact: Medium; mixed branches require explicit labeling.

## Interior

- `NBR 9050` | severity `high` | ergonomic circulation and room-use presets should remain readable to the user
  suggestion: Surface circulation conflicts and room ergonomics in interior presets and catalog guidance.
  affected elements: `furniture`, `kitchen_modules`, `bathroom_layouts`, `circulation`
  cost impact: Medium; room-kit adjustments affect furniture and cabinetry scope.
  documentation impact: Medium; interior plans need clearer circulation narrative.
- `Commercial practice` | severity `medium` | cabinetry and room kits should remain coherent with technical sheets and catalog presets
  suggestion: Keep kitchen, bathroom, bedroom and office kits aligned with their technical sheets.
  affected elements: `cabinetry`, `room_kits`, `furniture`
  cost impact: Medium; modular kit composition drives unit pricing and BOM quality.
  documentation impact: Medium; coherent kits reduce sheet/document mismatch.

## Topos

- `Site implantation` | severity `high` | true north, facade axis and project orientation must remain explicit before massing and sheets
  suggestion: Orient the site before massing, cost and documentation generation.
  affected elements: `site_orientation`, `true_north`, `facade_axis`, `shadow_preview`
  cost impact: Medium; orientation can change facade strategy, shading and envelope choices.
  documentation impact: High; implantation sheets lose value when north/facade are unclear.
- `Drainage guidance` | severity `medium` | terrain context, slope story and cut/fill hints should remain legible
  suggestion: Keep terrain and drainage decisions visible in site summaries and environmental detection.
  affected elements: `terrain`, `srtm`, `watercourses`, `urban_context`
  cost impact: Medium; slope and drainage context influence infrastructure and sitework cost.
  documentation impact: Medium; implantation narratives depend on readable terrain context.

## Flora

- `Landscape guidance` | severity `medium` | species grouping and maintenance hints should be climate-aware and visible
  suggestion: Prefer grouped climate-appropriate species with readable maintenance hints.
  affected elements: `trees`, `shrubs`, `groundcover`, `landscape_groups`
  cost impact: Medium; species and grouping choices affect planting, irrigation and maintenance cost.
  documentation impact: Medium; planting plans and schedules need coherent grouping.

## Naiade

- `Waterproofing practice` | severity `medium` | waterproofing scope and equipment notes should remain visible in summaries
  suggestion: Keep waterproofing and equipment hooks visible in summaries and cost handoffs.
  affected elements: `waterproofing`, `equipment`, `drainage_support`
  cost impact: Medium; waterproofing scope and equipment choice alter execution packages.
  documentation impact: Medium; hidden waterproofing assumptions weaken technical clarity.

## Saturno

- `Budget traceability` | severity `high` | regional fallback, composition source and confidence must be explicit in every estimate
  suggestion: Expose fallback reason, SINAPI code, composition code and regional preview in the DOM.
  affected elements: `budget_items`, `regional_preview`, `breakdown`, `compositions`
  cost impact: High; transparent fallback avoids false precision and improves budget trust.
  documentation impact: Medium; cost snapshots on sheets depend on readable provenance.
- `Documentation linkage` | severity `high` | building to cost to sheet flow should surface incomplete bindings instead of silently zeroing
  suggestion: Flag missing regional or catalog bindings instead of returning a visually empty budget.
  affected elements: `budgets`, `sheets`, `catalog_bindings`, `sinapi_bindings`
  cost impact: High; missing bindings can collapse estimate completeness and user trust.
  documentation impact: High; sheet cost areas must show status, not zeros without explanation.
