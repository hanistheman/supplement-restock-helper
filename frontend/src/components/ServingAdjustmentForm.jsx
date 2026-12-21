import { useState } from "react";

const inputClass =
  "text-xs px-2 py-1.5 border border-line rounded-md bg-bg text-ink focus:outline-none focus:border-accent";

export default function ServingAdjustmentForm({ onSubmit, onClose }) {
  const [amount, setAmount] = useState("1");
  const [adjustmentType, setAdjustmentType] = useState("extra_consumption");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await onSubmit({ amount: Number(amount), type: adjustmentType });
      setAmount("1");
      onClose?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mt-3 border-t border-line pt-3">
      <form className="flex gap-2 flex-wrap items-center" onSubmit={handleSubmit}>
        <label className="sr-only" htmlFor="serving-adjustment-amount">
          Number of servings
        </label>
        <input
          id="serving-adjustment-amount"
          type="number"
          min="0.01"
          step="any"
          inputMode="decimal"
          required
          value={amount}
          onChange={(event) => setAmount(event.target.value)}
          className={`${inputClass} w-20`}
        />
        <label className="sr-only" htmlFor="serving-adjustment-type">
          Adjustment type
        </label>
        <select
          id="serving-adjustment-type"
          value={adjustmentType}
          onChange={(event) => setAdjustmentType(event.target.value)}
          className={inputClass}
        >
          <option value="skipped">Skipped serving(s)</option>
          <option value="extra_consumption">Extra serving(s) consumed</option>
        </select>
        <button
          type="submit"
          disabled={submitting || amount === "" || Number(amount) <= 0}
          className="text-accent text-xs font-semibold disabled:opacity-50"
        >
          {submitting ? "Adding…" : "Add adjustment"}
        </button>
        {onClose && (
          <button
            type="button"
            className="text-ink-soft text-xs hover:text-critical"
            onClick={onClose}
          >
            Cancel
          </button>
        )}
      </form>
      {error && <p role="alert" className="text-critical text-xs mb-0 mt-1">{error}</p>}
    </div>
  );
}
