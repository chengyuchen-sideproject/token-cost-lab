/**
 * loop_circuit_breaker.mjs — Drop-in zero-dependency Node.js Agent Loop & Budget Circuit Breaker.
 */

import crypto from 'node:crypto';

export class AgentBudgetExceeded extends Error {
  constructor(message) {
    super(message);
    this.name = 'AgentBudgetExceeded';
  }
}

function stableStringify(obj) {
  if (obj === null || typeof obj !== 'object') return JSON.stringify(obj);
  if (Array.isArray(obj)) return `[${obj.map(stableStringify).join(',')}]`;
  const keys = Object.keys(obj).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${stableStringify(obj[k])}`).join(',')}}`;
}

export class AgentBudgetGuard {
  constructor({
    taskId,
    maxTurns = 12,
    maxUsd = 0.5,
    maxInputTokens = 250_000,
    maxIdenticalToolCalls = 3,
    inputUsdPer1M = 3.0,
    cachedInputUsdPer1M = 0.3,
    outputUsdPer1M = 15.0,
  }) {
    this.taskId = taskId;
    this.maxTurns = maxTurns;
    this.maxUsd = maxUsd;
    this.maxInputTokens = maxInputTokens;
    this.maxIdenticalToolCalls = maxIdenticalToolCalls;
    this.inputUsdPer1M = inputUsdPer1M;
    this.cachedInputUsdPer1M = cachedInputUsdPer1M;
    this.outputUsdPer1M = outputUsdPer1M;

    this.turns = 0;
    this.totalInputTokens = 0;
    this.totalCachedTokens = 0;
    this.totalOutputTokens = 0;
    this.totalUsd = 0;
    this._lastToolSig = null;
    this._repeatCount = 0;
  }

  recordTurn({ inputTokens, outputTokens, cachedInputTokens = 0, toolName = null, toolArgs = null }) {
    this.turns += 1;
    const cached = Math.min(cachedInputTokens, inputTokens);
    const uncached = Math.max(inputTokens - cached, 0);

    const turnUsd =
      (uncached / 1_000_000) * this.inputUsdPer1M +
      (cached / 1_000_000) * this.cachedInputUsdPer1M +
      (outputTokens / 1_000_000) * this.outputUsdPer1M;

    this.totalInputTokens += inputTokens;
    this.totalCachedTokens += cached;
    this.totalOutputTokens += outputTokens;
    this.totalUsd += turnUsd;

    if (toolName) {
      const payload = stableStringify({ tool: toolName, args: toolArgs || {} });
      const sig = crypto.createHash('sha256').update(payload).digest('hex').slice(0, 16);
      if (sig === this._lastToolSig) {
        this._repeatCount += 1;
      } else {
        this._lastToolSig = sig;
        this._repeatCount = 1;
      }
      if (this._repeatCount >= this.maxIdenticalToolCalls) {
        throw new AgentBudgetExceeded(
          `[${this.taskId}] Loop breaker tripped: tool '${toolName}' repeated ${this._repeatCount}x with identical args ($${this.totalUsd.toFixed(4)} spent).`
        );
      }
    }

    if (this.turns > this.maxTurns) {
      throw new AgentBudgetExceeded(`[${this.taskId}] Turn limit exceeded: ${this.turns}/${this.maxTurns}.`);
    }
    if (this.totalInputTokens > this.maxInputTokens) {
      throw new AgentBudgetExceeded(
        `[${this.taskId}] Input token ceiling exceeded: ${this.totalInputTokens}/${this.maxInputTokens}.`
      );
    }
    if (this.totalUsd > this.maxUsd) {
      throw new AgentBudgetExceeded(
        `[${this.taskId}] Dollar budget exceeded: $${this.totalUsd.toFixed(4)} > $${this.maxUsd.toFixed(4)}.`
      );
    }

    const hitRate = this.totalInputTokens ? (this.totalCachedTokens / this.totalInputTokens) * 100 : 0;
    return {
      taskId: this.taskId,
      turns: this.turns,
      totalUsd: Number(this.totalUsd.toFixed(4)),
      cacheHitRatePct: Number(hitRate.toFixed(1)),
    };
  }
}
