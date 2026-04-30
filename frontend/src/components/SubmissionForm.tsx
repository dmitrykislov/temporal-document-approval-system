import { forwardRef } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { SubmissionInput, submissionSchema } from "../types";

interface Props {
  onSubmit: (s: SubmissionInput) => Promise<void>;
}

export function SubmissionForm({ onSubmit }: Props) {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<SubmissionInput>({
    resolver: zodResolver(submissionSchema),
    mode: "onSubmit",
    defaultValues: { title: "", submitter: "", content: "" },
  });

  async function submit(data: SubmissionInput) {
    await onSubmit(data);
    reset();
  }

  return (
    <form
      onSubmit={handleSubmit(submit)}
      aria-label="submit-document"
      noValidate
      className="space-y-3"
    >
      <Field
        id="title"
        label="Document title"
        placeholder="Q4 expense report"
        error={errors.title?.message}
        {...register("title")}
      />
      <Field
        id="submitter"
        label="Submitter email"
        type="email"
        placeholder="alice@example.com"
        error={errors.submitter?.message}
        {...register("submitter")}
      />
      <TextArea
        id="content"
        label="Content"
        placeholder="Describe the document or paste a summary..."
        error={errors.content?.message}
        {...register("content")}
      />
      <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
        {isSubmitting ? "Submitting…" : "Submit for approval"}
      </button>
    </form>
  );
}

interface FieldBaseProps {
  id: string;
  label: string;
  error?: string;
}

const Field = forwardRef<
  HTMLInputElement,
  FieldBaseProps & React.InputHTMLAttributes<HTMLInputElement>
>(function Field({ id, label, error, ...rest }, ref) {
  return (
    <div>
      <label
        htmlFor={id}
        className="block text-[13px] font-medium text-slate-700 mb-1.5"
      >
        {label}
      </label>
      <input
        id={id}
        ref={ref}
        className="field-input"
        aria-invalid={!!error}
        aria-describedby={error ? `${id}-error` : undefined}
        {...rest}
      />
      {error && (
        <div id={`${id}-error`} className="mt-1 text-xs text-danger">
          {error}
        </div>
      )}
    </div>
  );
});

const TextArea = forwardRef<
  HTMLTextAreaElement,
  FieldBaseProps & React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(function TextArea({ id, label, error, ...rest }, ref) {
  return (
    <div>
      <label
        htmlFor={id}
        className="block text-[13px] font-medium text-slate-700 mb-1.5"
      >
        {label}
      </label>
      <textarea
        id={id}
        ref={ref}
        className="field-input min-h-24 resize-y"
        aria-invalid={!!error}
        aria-describedby={error ? `${id}-error` : undefined}
        {...rest}
      />
      {error && (
        <div id={`${id}-error`} className="mt-1 text-xs text-danger">
          {error}
        </div>
      )}
    </div>
  );
});
