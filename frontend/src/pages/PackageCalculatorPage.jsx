import { useMemo, useState } from "react";

const inputClass =
  "font-body text-sm font-normal text-ink border border-line rounded-lg px-3 py-2.5 bg-bg focus:outline-none focus:border-accent";
const labelClass = "flex flex-col gap-1.5 text-[13px] font-semibold text-ink-soft";
const DAYS_PER_UNIT = { day: 1, week: 7, month: 30.4375, year: 365.25 };

function formatDuration(days) {
  if (days < 1) return "Less than 1 day";
  const years = Math.floor(days / 365.25);
  const months = Math.floor((days % 365.25) / 30.4375);
  const remainingDays = Math.round(days - years * 365.25 - months * 30.4375);
  const parts = [];
  if (years) parts.push(`${years} ${years === 1 ? "year" : "years"}`);
  if (months) parts.push(`${months} ${months === 1 ? "month" : "months"}`);
  if (!years && !months && remainingDays) parts.push(`${remainingDays} ${remainingDays === 1 ? "day" : "days"}`);
  if (years && !months && remainingDays) parts.push(`${remainingDays} ${remainingDays === 1 ? "day" : "days"}`);
  return parts.join(", ") || "1 day";
}

export default function PackageCalculatorPage() {
  const [packageSize, setPackageSize] = useState("");
  const [useAmount, setUseAmount] = useState("");
  const [frequency, setFrequency] = useState("");
  const [unit, setUnit] = useState("day");

  const estimate = useMemo(() => {
    const size = Number(packageSize);
    const amount = Number(useAmount);
    const count = Number(frequency);
    if (!(size > 0) || !(amount > 0) || !(count > 0)) return null;
    const days = (size / amount) * count * DAYS_PER_UNIT[unit];
    return { days, duration: formatDuration(days) };
  }, [packageSize, useAmount, frequency, unit]);

  return (
    <main className="max-w-2xl mx-auto px-6 pt-14 pb-24">
      <p className="font-mono text-xs tracking-widest uppercase text-accent mb-1.5">Quick estimate</p>
      <h1 className="font-display text-3xl font-semibold tracking-tight mt-0 mb-3">How long will it last?</h1>
      <p className="text-ink-soft text-[15px] leading-relaxed mt-0 mb-8 max-w-lg">
        Enter the package size and how much you use. Your estimate updates as you type and stays in this browser.
      </p>

      <section className="bg-paper border border-line rounded-2xl p-6 sm:p-8">
        <div className="grid gap-5 sm:grid-cols-2">
          <label className={labelClass}>
            Total doses in package
            <input type="number" min="0.01" step="any" inputMode="decimal" value={packageSize} onChange={(e) => setPackageSize(e.target.value)} placeholder="e.g. 90 doses" className={inputClass} />
          </label>
          <label className={labelClass}>
            Doses per use
            <input type="number" min="0.01" step="any" inputMode="decimal" value={useAmount} onChange={(e) => setUseAmount(e.target.value)} placeholder="e.g. 2 doses" className={inputClass} />
          </label>
        </div>

        <div className={`${labelClass} mt-5`}>
          How often you use it
          <div className="grid grid-cols-[1fr_1fr] gap-3">
            <input type="number" min="0.01" step="any" inputMode="decimal" value={frequency} onChange={(e) => setFrequency(e.target.value)} placeholder="e.g. 3 times" className={inputClass} aria-label="Use frequency" />
            <select value={unit} onChange={(e) => setUnit(e.target.value)} className={inputClass} aria-label="Frequency unit">
              <option value="day">times per day</option>
              <option value="week">times per week</option>
              <option value="month">times per month</option>
              <option value="year">times per year</option>
            </select>
          </div>
          <span className="text-xs font-normal text-ink-soft">For example, if you use it twice a week, enter 2 and choose “times per week.”</span>
        </div>

        <div className="mt-7 rounded-xl bg-accent-soft p-5" aria-live="polite" aria-atomic="true">
          <p className="font-mono text-[11px] tracking-widest uppercase text-accent mt-0 mb-1">Estimated package life</p>
          {estimate ? (
            <>
              <p className="font-display text-2xl font-semibold text-ink m-0">{estimate.duration}</p>
              <p className="text-sm text-ink-soft mt-1 mb-0">About {estimate.days.toLocaleString(undefined, { maximumFractionDigits: 1 })} days</p>
            </>
          ) : (
            <p className="text-sm text-ink-soft m-0">Enter positive amounts to see an estimate.</p>
          )}
        </div>
        <p className="text-xs text-ink-soft leading-relaxed mt-4 mb-0">Month and year calculations use average calendar lengths. Actual package life depends on your use.</p>
      </section>
    </main>
  );
}
