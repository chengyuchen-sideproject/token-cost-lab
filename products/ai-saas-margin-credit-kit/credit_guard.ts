/**
 * AI SaaS Margin & Credit Metering Kit (v1.0)
 * Drop-in TypeScript / Edge / Next.js Credit Guard Middleware
 *
 * Prevents flat-rate margin collapse by metering:
 *  - Input / Cached / Output / Reasoning tokens
 *  - Web search tool calls & container execution minutes
 *  - Regional geo multipliers (e.g., 1.1x US residency)
 */

export interface ModelRateCard {
  inputPer1M: number;
  cachedInputPer1M: number;
  outputPer1M: number;
  reasoningPer1M?: number;
  webSearchPer1K?: number;
  containerPer20Min?: number;
  geoMultiplier?: number;
}

export interface UsageMetrics {
  modelKey: string;
  inputTokens: number;
  cachedInputTokens?: number;
  outputTokens: number;
  reasoningTokens?: number;
  webSearchCalls?: number;
  containerMinutes?: number;
}

export interface WalletRecord {
  userId: string;
  creditsRemaining: number; // 1,000 credits = $1.00 API COGS
  hardCapUsd: number;
  spentUsd: number;
  softWarnRatio?: number;
}

export interface MeteringResult {
  allowed: boolean;
  action: "allow" | "allow_with_warning" | "downgrade_model" | "block_topup_required";
  costUsd: number;
  creditsDeducted: number;
  creditsRemaining: number;
  suggestedFallbackModel?: string;
}

export const DEFAULT_RATE_CARDS: Record<string, ModelRateCard> = {
  "gpt-6.2-astra": {
    inputPer1M: 8.0,
    cachedInputPer1M: 0.4,
    outputPer1M: 40.0,
    reasoningPer1M: 40.0,
    webSearchPer1K: 25.0,
    containerPer20Min: 0.12,
  },
  "gpt-6.2-sol": {
    inputPer1M: 2.0,
    cachedInputPer1M: 0.1,
    outputPer1M: 10.0,
    reasoningPer1M: 10.0,
    webSearchPer1K: 10.0,
    containerPer20Min: 0.06,
  },
  "gpt-6-luna": {
    inputPer1M: 0.1,
    cachedInputPer1M: 0.01,
    outputPer1M: 0.5,
  },
  "claude-sonnet-5.5": {
    inputPer1M: 2.0,
    cachedInputPer1M: 0.2,
    outputPer1M: 10.0,
    reasoningPer1M: 10.0,
  },
  "gemini-3.8-flash-std": {
    inputPer1M: 1.5,
    cachedInputPer1M: 0.15,
    outputPer1M: 7.5,
  },
};

export function calculateCostUsd(
  metrics: UsageMetrics,
  rateCards: Record<string, ModelRateCard> = DEFAULT_RATE_CARDS
): number {
  const card = rateCards[metrics.modelKey];
  if (!card) {
    throw new Error(`Unknown modelKey: ${metrics.modelKey}`);
  }
  const geo = card.geoMultiplier ?? 1.0;
  const tokenCost =
    ((metrics.inputTokens / 1_000_000) * card.inputPer1M +
      ((metrics.cachedInputTokens ?? 0) / 1_000_000) * card.cachedInputPer1M +
      (metrics.outputTokens / 1_000_000) * card.outputPer1M +
      ((metrics.reasoningTokens ?? 0) / 1_000_000) * (card.reasoningPer1M ?? 0)) *
    geo;

  const toolCost =
    ((metrics.webSearchCalls ?? 0) / 1000) * (card.webSearchPer1K ?? 0) +
    ((metrics.containerMinutes ?? 0) / 20) * (card.containerPer20Min ?? 0);

  return Number((tokenCost + toolCost).toFixed(6));
}

export function evaluateCreditGuard(
  wallet: WalletRecord,
  estimatedMetrics: UsageMetrics,
  options: {
    creditsPerUsdCogs?: number;
    fallbackModel?: string;
    hardBlockOnCap?: boolean;
  } = {}
): MeteringResult {
  const creditsPerUsd = options.creditsPerUsdCogs ?? 1000;
  const costUsd = calculateCostUsd(estimatedMetrics);
  const creditsDeducted = Number((costUsd * creditsPerUsd).toFixed(4));
  const projectedSpent = wallet.spentUsd + costUsd;

  if (projectedSpent > wallet.hardCapUsd) {
    if (options.hardBlockOnCap) {
      return {
        allowed: false,
        action: "block_topup_required",
        costUsd,
        creditsDeducted: 0,
        creditsRemaining: wallet.creditsRemaining,
      };
    }
    return {
      allowed: true,
      action: "downgrade_model",
      costUsd,
      creditsDeducted,
      creditsRemaining: Math.max(0, Number((wallet.creditsRemaining - creditsDeducted).toFixed(4))),
      suggestedFallbackModel: options.fallbackModel ?? "gpt-6-luna",
    };
  }

  const nextRemaining = Math.max(0, Number((wallet.creditsRemaining - creditsDeducted).toFixed(4)));
  const warnRatio = wallet.softWarnRatio ?? 0.8;
  const utilization = wallet.hardCapUsd > 0 ? projectedSpent / wallet.hardCapUsd : 0;

  return {
    allowed: true,
    action: utilization >= warnRatio ? "allow_with_warning" : "allow",
    costUsd,
    creditsDeducted,
    creditsRemaining: nextRemaining,
  };
}
