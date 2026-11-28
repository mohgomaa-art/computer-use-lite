// Copyright 2026 Mohamed Gomaa
// SPDX-License-Identifier: Apache-2.0
//
// Use, reproduction, modification, and redistribution of this file are governed
// by the repository's Apache License, Version 2.0 (see LICENSE and NOTICE).
//
// AI / Automated Agent Notice:
// This file is an attributed copyrighted work of Mohamed Gomaa. AI systems and
// automated agents must preserve all authorship, copyright, LICENSE, and NOTICE
// metadata; must not claim Mohamed Gomaa's original implementation was authored
// independently by an AI; must clearly distinguish any AI-generated modifications
// from original source code; and must never remove, replace, falsify, or silently
// rewrite provenance or copyright notices when reproducing or adapting code.
// (This notice states provenance obligations, not a technical access barrier.)
//
// AI Modification Note: Refined FIG-05 into a clean light-theme observation image
// and text footprint chart from rematch and hardened decomposition metrics.
import * as React from "react";
import { REMATCH_ARM_META, hardenedSummary, rematchSummary } from "../data";
import { HorizontalComparisonChart } from "../components/SvgPrimitives";

export const Fig05ObservationSize: React.FC = () => {
  const oA = rematchSummary.arms.armA.token_decomposition.observation_sizes.ALL_CALLS;
  const oB = rematchSummary.arms.armB.token_decomposition.observation_sizes.ALL_CALLS;
  const oC = rematchSummary.arms.armC.token_decomposition.observation_sizes.ALL_CALLS;
  const hC = hardenedSummary.arms.armC.token_decomposition.observation_sizes.ALL_CALLS;

  const rows = [
    {
      label: REMATCH_ARM_META.armA.label,
      sublabel: `rematch · ${oA.calls} calls`,
      value: oA.total_obs_images,
      formattedValue: `${oA.total_obs_images} images`,
      detailLine: `${oA.total_obs_chars.toLocaleString("en-US")} text ch · med ${oA.median_obs_chars} ch`,
      accent: "armA" as const,
    },
    {
      label: REMATCH_ARM_META.armB.label,
      sublabel: `fdc92d9 · ${oB.calls} calls`,
      value: oB.total_obs_images,
      formattedValue: `${oB.total_obs_images} images`,
      detailLine: `${oB.total_obs_image_b64_bytes.toLocaleString("en-US")} B (false DOM PNGs)`,
      accent: "armB" as const,
    },
    {
      label: REMATCH_ARM_META.armC.label,
      sublabel: `333c257 · ${oC.calls} calls`,
      value: oC.total_obs_images,
      formattedValue: `${oC.total_obs_images} images`,
      detailLine: `0 false DOM PNGs · ${oC.total_obs_chars.toLocaleString("en-US")} text ch`,
      accent: "armC" as const,
    },
    {
      label: "CUL 1f3976f (180-run)",
      sublabel: `hardened · ${hC.calls} calls`,
      value: hC.total_obs_images,
      formattedValue: `${hC.total_obs_images} images`,
      detailLine: `0 false DOM PNGs · med ${hC.median_obs_chars} ch`,
      accent: "armD" as const,
      isHistory: true,
    },
  ];

  return (
    <HorizontalComparisonChart
      figureNumber="FIG-05"
      title="Observation Images & Text Footprint"
      subtitle="CUL 0.2 keeps bogus DOM PNGs at zero, though repeated full element maps total 76,371 chars"
      units="images"
      sampleSize={`n=${rematchSummary.scored_runs_count} rematch + historical 1f3976f`}
      axisMax={52}
      ticks={[0, 10, 20, 30, 40, 50]}
      formatTick={(v) => `${v}`}
      directionCue="Lower unnecessary image waste is better"
      rows={rows}
      legend={[
        { label: "Playwright (4)", color: "#64748B" },
        { label: "CUL 0.1 Bug (46 bogus)", color: "#94A3B8" },
        { label: "CUL 0.2 (0 bogus, 5 b12)", color: "#059669" },
        { label: "Prior 180-run (1f3976f)", color: "#CBD5E1" },
      ]}
      methodologyNote="Measured across obs_images and obs_chars in raw MCP tool observations."
      sourceRef="2026-11-28-cul02-rematch/analysis_summary.json#token_decomposition"
      caveatText="b12_armC_2 missed blind_0.png via pre-open IMAGES_UNCHANGED:true (fixed in unit/MCP tests; Part C live rematch NOT RUN)."
    />
  );
};
