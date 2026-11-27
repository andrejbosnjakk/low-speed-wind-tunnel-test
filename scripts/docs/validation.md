# Verification record

Verified on 10 November 2026.

- 15 automated tests passed, covering reference conditions, surface force/moment signs, centre of pressure, constant-pressure cancellation, geometry order, missing endpoints, wake static-pressure recovery, invalid pressures, radian-based lift fitting, tau conversion, correction gating, missing data and invalid CSVs.
- A separate synthetic end-to-end run processed 12 conditions through all ten stages and produced 38 figures (each PNG/PDF/SVG) and 18 tables (each CSV/LaTeX). These outputs are watermarked as software-test data. The demo does not validate unknown real acquisition mappings or scientific assumptions.
- Browser checks verified the empty experimental state, analysis control, persisted task selection, synthetic gallery and return to experimental mode.
- HTTP checks verified that changing configuration marks results outdated and restoring the original configuration clears that flag.
- The report compiled successfully using the desktop editor's built-in LaTeX compiler. All ten section content files are empty. No report prose or experimental results were inserted.

Still to establish experimentally: model dimensions and area convention, channel mappings and pressure references, tare/support corrections, instrumentation uncertainty, linear-fit interval, numerical solver settings, observations and the exact tunnel-correction equation. The latter is gated pending verification of the supplied lecture slide's dimensional/grouping ambiguity.

This record describes checks on the originating workspace. The shared copy contains a blank personal-details template and excludes course documents, real measurements, and generated outputs. Regenerate synthetic outputs with `python scripts/run.py demo`.
