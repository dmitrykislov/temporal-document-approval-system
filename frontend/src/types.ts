import { z } from "zod";

export const decisionEnum = z.enum(["APPROVED", "REJECTED", "ESCALATED"]);
export type Decision = z.infer<typeof decisionEnum>;

export const submissionSchema = z.object({
  title: z
    .string()
    .min(1, "Title is required")
    .max(200, "Title is at most 200 characters"),
  submitter: z
    .string()
    .min(3, "Submitter is required")
    .email("Must be a valid email"),
  content: z.string().min(1, "Content is required"),
});
export type SubmissionInput = z.infer<typeof submissionSchema>;

export interface PendingSubmission {
  workflow_id: string;
  title: string | null;
  submitter: string | null;
  started_at: string | null;
}

export interface ReviewerInput {
  decision: Decision;
  reviewer?: string | null;
}

export interface SubmissionStatus {
  submission_id: string;
  title: string;
  submitter: string;
  review_received: boolean;
  decision: Decision | null;
  reviewer: string | null;
}

export interface DecisionRecord {
  submission_id: string;
  title: string;
  submitter: string;
  decision: Decision;
  reviewer: string | null;
  recorded_at: string;
}

export class ApiError extends Error {
  status: number;
  detail: string;
  constructor(status: number, detail: string) {
    super(`[${status}] ${detail}`);
    this.status = status;
    this.detail = detail;
  }
}
