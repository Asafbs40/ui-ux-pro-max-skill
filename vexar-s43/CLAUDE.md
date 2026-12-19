# VEXAR S-43: standing rules for work in this folder

- **Latency is the only criterion for technical choices.** Fairness (AEQUITAS) and safety are never traded away.
- **Presentation principle ("the glass and the juice"), owner rule 2026-12-19.** Apply `PRESENTATION.md` to every decision:
  - Keep the juice: latency, fairness, grip and the camera.
  - Then design the glass on purpose: what the customer sees first, touches first and keeps.
  - Sell one chassis in three glasses (Garage / Race / Signature) with identical race performance.
  - Every garnish must be true: only measured numbers, no fake scarcity.
  - The visible design must be ours: no copies of real cars' bodies.
  - Every report opens with the hero image.
- The shell is the original **RX-1 "Negev"** rally shell, `cad/ref/RX1.stl`, built by `cad/shell_rx1.py`.
  - It must pass the gate: `python cad/shell_check.py cad/ref/RX1.stl`.
  - GT-R V2 and Subaru SB03 are copies of real designs: reference and display studies only, never for sale.
- The camera is fixed at x 26.3, z 24.8, tilt 6° ("אל תעביר את המיקום מצלמה").
- Owner-facing replies are in Hebrew. Code and identifiers stay in English.
- Release limits:
  - paymentsLive=false.
  - No emails. Publish nothing.
  - Never use supplier (AliExpress) photos.
