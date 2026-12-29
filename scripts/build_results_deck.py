"""Build the results deck from RESULTS.md.

Separate from the proposal deck so the two can be presented independently.

Run from the repo root:
    python scripts/build_results_deck.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pptx.util import Inches  # noqa: E402

from deck_style import (AMBER, CHARCOAL, HEAD_FONT, MUTED, TINT_GREY, WHITE,  # noqa: E402
                        blank, bullet_slide, fill, new_deck, table_slide, textbox,
                        three_card_slide, two_card_slide, write)

OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "results_deck.pptx"


def build() -> Path:
    prs = new_deck()

    # 1 — title
    s = blank(prs)
    fill(s, CHARCOAL)
    tf = textbox(s, Inches(1.0), Inches(2.2), Inches(11.3), Inches(2.2))
    write(tf, "Open-Set Driver Identification", size=42, color=WHITE, bold=True,
          font=HEAD_FONT, space_after=8, first=True)
    write(tf, "Results", size=42, color=AMBER, bold=True, font=HEAD_FONT,
          space_after=16)
    write(tf, "46 drivers · 62 audited J1939 channels · 120 s windows", size=18,
          color=TINT_GREY)
    tf2 = textbox(s, Inches(1.0), Inches(5.4), Inches(11.3), Inches(0.9))
    write(tf2, "Per-driver chronological split · every number traceable to a "
               "pipeline stage and manifest", size=13, color=MUTED, first=True)

    # 2 — headline
    table_slide(
        prs, "Headline", "Four questions, four answers",
        ["Question", "Answer"],
        [["Can a driver be identified from CAN behaviour?",
          "Yes — 35.9% top-1, 69.1% top-5 of 46 drivers (16.5x random)"],
         ["Does the foundation model beat expert features?",
          "Per window no (30.9% vs 35.9%); pooled per driver it leads (52.2% vs 43.5%) — about four drivers"],
         ["Is the pre-trained prior worth anything?",
          "Yes, +6 to +8 points over the same architecture trained from scratch"],
         ["Can the system reject a driver it never enrolled?",
          "No — AUROC 0.50-0.55 across five scoring rules: chance"],
         ["What mattered most?",
          "Channel breadth (8 → 62: 16.8% → 35.9%), then the classifier, then the representation"]],
        col_w=[4.0, 7.9], row_h=Inches(0.72), body_size=12,
        notes="The positive result is the closed-set identification; the negative result is open-set rejection. Both are real.")

    # 3 — closed set
    table_slide(
        prs, "Closed-set identification", "Same windows, same split — only the representation differs",
        ["Representation", "Regime", "Top-1", "Top-2", "Top-5", "Pooled"],
        [["Expert aggregates (9 per channel)", "Random Forest", "35.9%", "49.2%", "69.1%", "43.5%"],
         ["Mantis, pre-trained", "fine-tuned end to end", "30.9%", "43.0%", "59.4%", "52.2%"],
         ["Mantis, frozen", "trained head (0.1 min)", "25.0%", "38.3%", "59.4%", "43.5%"],
         ["Mantis, random init", "trained from scratch", "23.0%", "33.6%", "52.7%", "45.7%"],
         ["Mantis, frozen", "nearest centroid", "14.8%", "24.6%", "44.9%", "—"]],
        col_w=[3.4, 2.6, 1.2, 1.2, 1.2, 1.2], row_h=Inches(0.5), body_size=12,
        notes="Three readings. The classifier matters more than the representation: the same frozen embeddings go from 14.8% under nearest-centroid to 28.5% under a trained head. Pre-training is worth +4.3 points over scratch, the clean RQ2 answer. And the pooled ordering rests on about three drivers, so neither side wins there.")

    three_card_slide(
        prs, "Reading the comparison", "Three conclusions, in order of importance",
        [("1. THE CLASSIFIER BEAT THE REPRESENTATION",
          ["Same frozen embeddings: **14.8%** with nearest-centroid",
           "**25.0%** with a trained head",
           "A 10-point swing, no change to the features",
           "Our first \"frozen is weak\" read was partly an artefact of a weak classifier"]),
         ("2. PRE-TRAINING IS WORTH +6 TO +8 POINTS",
          ["Fine-tuned **30.9%** vs from scratch **23.0%**",
           "Identical architecture, schedule and split",
           "Larger than the EEG study's +0.3 to +5 points",
           "The weak form of the hypothesis holds; the strong form does not"]),
         ("3. POOLING IS THE DEPLOYMENT METRIC",
          ["Fine-tuned **52.2%** vs expert features **43.5%**",
           "Every method gains 14-25 points under pooling",
           "But 46 drivers → each is 2.2 points: a ~4-driver gap",
           "A fleet identifies over minutes, not one window"])],
        notes="The honest summary: expert features and the adapted foundation model land in the same place, and the engineering choices around them mattered more than the choice between them.")

    # 4 — what mattered
    two_card_slide(
        prs, "What actually drove performance",
        "The model was never the constraint",
        ("CHANNEL BREADTH DOMINATES",
         ["8 channels, 51 s → **7.5%** validation top-1",
          "8 channels, 120 s → 11.3%",
          "**62 channels, 120 s → 38.2%**",
          "A 5x swing from the data configuration alone",
          "Pooling a driver's windows into one decision → **56.5%**"]),
        ("HOW WE FOUND IT",
         ["Frozen encoder scored **11.6%**, expert aggregates **12.1%** on the narrow set",
          "Two unrelated representations agreeing is evidence about the **data**, not the models",
          "That equality is what pointed upstream",
          "Cheapest diagnostic in the project"]),
        notes="This is the methodological lesson worth repeating: when two very different representations agree, stop tuning models and look at the inputs.")

    # 5 — open set
    three_card_slide(
        prs, "Open-set rejection fails — and we checked that it is not our bug",
        "36 known / 10 unknown drivers, 5 partitions, threshold calibrated on known drivers only",
        [("FIVE SCORING RULES, ALL AT CHANCE",
          ["Euclidean 0.513 · cosine 0.531",
           "Nearest/second ratio 0.518",
           "Mahalanobis 0.545",
           "Max-probability 0.550",
           "Chance = 0.500"]),
         ("BUT THE REPRESENTATIONS ARE NOT EMPTY",
          ["Closed-set among the 36 enrolled still works",
           "13.8% top-1 embeddings · 13.3% aggregates",
           "So identity information exists…",
           "…it just carries no 'is this person enrolled?' signal"]),
         ("CONTROLS PASS",
          ["Planted fingerprints → **100% top-1, AUROC 1.000**",
           "Structureless noise → 1.9%, AUROC 0.50",
           "The machinery detects separation when it exists",
           "The negative result is the data, not the code"])],
        notes="Reporting a single weak score would invite 'you chose a bad score'. Five rules plus synthetic controls closes that off.")

    # 6 — leakage discipline
    two_card_slide(
        prs, "Is 35.9% real, or leakage?",
        "The audit the published CAN literature omits",
        ("NO CHANNEL IS A LEAK",
         ["η² per channel vs driver, training windows only",
          "**No channel reaches 0.90**",
          "Highest: SPN 2978 (parasitic losses) at 0.694",
          "Then 515 (0.577), 3251 (0.540), 92 (0.517), 2432 (0.501)",
          "Embeddings: driver η² 0.132 vs **trip phase 0.031**"]),
        ("AND THE HEADLINE DOES NOT REST ON THEM",
         ["All 62 channels → **35.9%**",
          "Minus the 5 watch-listed → 33.2% (**−2.7%**)",
          "Only 8 direct actions → 16.8% (−19.1%)",
          "So the result survives removing every suspicious channel",
          "Earlier work's 99.6% collapsed to 29% under this discipline"]),
        notes="This is the contribution that distinguishes the work: Kwak's top features were transmission oil temperature and fuel trim, signals a driver cannot manipulate.")

    # 7 — limitation
    bullet_slide(
        prs, "The limitation that bounds everything", "One drive per driver",
        ["Every driver drove the route **exactly once**, on a different day — so driver identity and trip conditions are **confounded by construction**",
         "No split, model or metric separates \"how Driver 7 drives\" from \"what that Tuesday looked like\"",
         "All closed-set numbers are therefore **same-session**: an upper bound on deployment performance",
         "Shin et al. (2025) measured that gap on CAN data: **67–78% within a session vs 33–49% across** a 20-month one",
         "Open-set suffers worse: an unknown driver is also an unknown day, so a rejection may fire on unfamiliar *conditions*",
         "**What would settle it:** KCID (2025) — 16 drivers, 4 vehicles, repeat sessions per driver"],
        size=14,
        notes="State this before anyone asks. It is the first question a reviewer will raise, and the honest answer is that this dataset cannot answer it.")

    # 8 — next
    bullet_slide(
        prs, "Where this goes next", "Ordered by expected value",
        ["**Evidence pooling as the headline metric** — 52.2% per driver versus 30.9% per window; a fleet identifies a driver over minutes, not one window",
         "**More epochs / tuned schedule** — 30 epochs at a fixed lr was a first pass, not a tuned one; the fine-tuned arm was still improving",
         "**Open-set needs a trained objective** — distance in an unsupervised embedding is at chance; metric learning or episodic training is the next lever",
         "**Cross-session validation on KCID** — the only way to test whether any of this survives a new day",
         "**Window sweep beyond 180 s** — 120 s beat both 51 s and 180 s, so the optimum is bracketed but not resolved"],
        size=14, dark=True,
        notes="The pooling result is the most under-sold number in the project: it is both higher and closer to the real deployment question.")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PATH)
    return OUT_PATH


if __name__ == "__main__":
    print(f"wrote {build()}")
