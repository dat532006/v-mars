export function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(value, max));
}

export function formatTime(seconds: number): string {
  if (isNaN(seconds)) return "0:00";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 10);
  return `${m}:${s.toString().padStart(2, "0")}.${ms}`;
}

export function toPlayerTime(
  absoluteTime: number,
  start: number,
  duration: number,
): number {
  return clamp(absoluteTime - start, 0, duration);
}

export function toAbsoluteTime(playerTime: number, start: number): number {
  return start + playerTime;
}
