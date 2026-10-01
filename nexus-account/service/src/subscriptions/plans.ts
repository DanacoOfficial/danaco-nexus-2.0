/**
 * Plany subskrypcji i limity egzekwowane przez usługi (Cloud — miejsce, Assistant — tokeny modeli
 * serwerowych, Account — urządzenia). Plan trafia do access tokenu (`plan`), więc usługi nie odpytują
 * Account przy każdym żądaniu; zmiana planu obowiązuje od następnego odświeżenia tokenu (≤ 10 min).
 */
export const PLAN_IDS = ['free', 'plus', 'business'] as const;
export type PlanId = (typeof PLAN_IDS)[number];

export interface PlanLimits {
  readonly cloudStorageBytes: number;
  readonly cloudMaxFileBytes: number;
  readonly assistantMonthlyTokens: number;
  readonly devices: number;
  readonly fileVersionsRetentionDays: number;
}

const GIB = 1024 ** 3;

export const PLANS: Record<PlanId, PlanLimits> = {
  free: {
    cloudStorageBytes: 5 * GIB,
    cloudMaxFileBytes: 2 * GIB,
    assistantMonthlyTokens: 200_000,
    devices: 5,
    fileVersionsRetentionDays: 30,
  },
  plus: {
    cloudStorageBytes: 200 * GIB,
    cloudMaxFileBytes: 20 * GIB,
    assistantMonthlyTokens: 5_000_000,
    devices: 20,
    fileVersionsRetentionDays: 180,
  },
  business: {
    cloudStorageBytes: 1024 * GIB,
    cloudMaxFileBytes: 50 * GIB,
    assistantMonthlyTokens: 20_000_000,
    devices: 50,
    fileVersionsRetentionDays: 365,
  },
};
