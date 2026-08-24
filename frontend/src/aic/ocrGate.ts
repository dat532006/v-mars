import { OCR_TEXT_GATE_CONTRACT } from "./ocrGateContract.generated.ts";

/** Display/benchmark contract only. This function is not retrieval authority. */
export function normalizeQueryVi(queryVi: string): string {
  return queryVi.normalize("NFC").replace(/\s+/gu, " ").trim().toLowerCase();
}

const TEXT_BEARING = new RegExp(OCR_TEXT_GATE_CONTRACT.pattern, "iu");

export function isTextBearingQuery(queryVi: string): boolean {
  return TEXT_BEARING.test(normalizeQueryVi(queryVi));
}

export const OCR_TEXT_GATE_VERSION = OCR_TEXT_GATE_CONTRACT.detector_version;
