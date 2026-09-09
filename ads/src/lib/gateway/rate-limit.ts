type WindowState = { timestamps: number[] };

const windows = new Map<string, WindowState>();

export function consumeRateLimit(keyId: string, limitPerMinute: number): boolean {
  const now = Date.now();
  const windowStart = now - 60_000;
  const state = windows.get(keyId) ?? { timestamps: [] };
  state.timestamps = state.timestamps.filter((ts) => ts > windowStart);
  if (state.timestamps.length >= limitPerMinute) {
    windows.set(keyId, state);
    return false;
  }
  state.timestamps.push(now);
  windows.set(keyId, state);
  return true;
}
