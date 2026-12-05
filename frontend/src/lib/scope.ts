import type { ContextProfile } from '../types';

/** A stable colour per context id, so the active scope is recognisable at a glance. */
export const contextColor = (id: string): string => {
  let h = 0;
  for (let i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) >>> 0;
  return `hsl(${h % 360} 65% 45%)`;
};

export const contextLabel = (c: ContextProfile | null | undefined): string => (c ? `${c.name} (${c.type})` : 'no context selected');

export const fmtPct = (v: number | null | undefined, digits = 1): string => (v === null || v === undefined ? 'n/a' : `${v.toFixed(digits)}%`);
export const fmt = (v: number | null | undefined, digits = 3): string => (v === null || v === undefined ? 'n/a' : v.toFixed(digits));
