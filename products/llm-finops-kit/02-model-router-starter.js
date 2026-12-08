/**
 * Starter Multi-Model Cost Router (OpenAI-compatible / OpenRouter)
 * Automatically routes lightweight requests to budget models ($0.10/1M)
 * and reserves flagship models only for complex tasks.
 */

export const ROUTE_TABLE = {
  simple: { model: 'anthropic/claude-haiku-5.5', maxTokens: 400 },
  balanced: { model: 'anthropic/claude-sonnet-5.5', maxTokens: 1500 },
  reasoning: { model: 'google/gemini-4-argon', maxTokens: 4000 }
};

export function classifyComplexity(prompt, { requiresCode = false, requiresDeepReasoning = false } = {}) {
  if (requiresDeepReasoning) return 'reasoning';
  if (requiresCode || prompt.length > 6000) return 'balanced';
  return 'simple';
}

export async function callRoutedLLM({ apiKey, systemPrompt, userPrompt, options = {} }) {
  const tier = classifyComplexity(userPrompt, options);
  const { model, maxTokens } = ROUTE_TABLE[tier];

  const res = await fetch('https://openrouter.ai/api/v1/chat/completions', {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${apiKey}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      model,
      max_tokens: options.maxTokens || maxTokens,
      messages: [
        // Keep static system prompt first to maximize provider prompt caching
        { role: 'system', content: systemPrompt },
        { role: 'user', content: userPrompt }
      ]
    })
  });

  if (!res.ok) throw new Error(`LLM request failed: ${res.status}`);
  const data = await res.json();
  return { tier, model, reply: data.choices?.[0]?.message?.content || '', usage: data.usage };
}
