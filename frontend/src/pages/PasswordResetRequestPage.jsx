import { useState } from "react";
import { Link } from "react-router-dom";
import { auth } from "../api";

export default function PasswordResetRequestPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState(null);
  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await auth.requestPasswordReset(email);
      setSubmitted(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-sm mx-auto px-6 pt-20">
      <p className="font-mono text-xs tracking-widest uppercase text-accent mb-1.5">Account recovery</p>
      <h1 className="font-display text-2xl font-semibold mb-3 mt-0">Reset your password</h1>
      {submitted ? (
        <>
          <p className="text-sm text-ink-soft">If an account exists for that email, password reset instructions have been sent.</p>
          <p className="text-sm text-ink-soft mt-5"><Link to="/login" className="text-accent font-semibold hover:underline">Back to log in</Link></p>
        </>
      ) : (
        <>
          <p className="text-sm text-ink-soft mb-5">Enter your account email and we’ll send you a reset token.</p>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3.5">
            <label className="flex flex-col gap-1.5 text-[13px] font-semibold text-ink-soft">
              Email
              <input type="email" required autoFocus value={email} onChange={(event) => setEmail(event.target.value)} className="font-body text-sm font-normal text-ink border border-line rounded-lg px-2.5 py-2 bg-paper focus:outline-none focus:border-accent" />
            </label>
            {error && <p className="text-critical text-[13px] m-0">{error}</p>}
            <button type="submit" disabled={submitting} className="bg-accent text-white font-semibold text-sm rounded-lg px-4.5 py-2.5 hover:shadow-lg hover:shadow-accent/25 active:translate-y-px transition disabled:opacity-60 mt-1">
              {submitting ? "Sending…" : "Send reset instructions"}
            </button>
          </form>
          <p className="text-sm text-ink-soft mt-5"><Link to="/login" className="text-accent font-semibold hover:underline">Back to log in</Link></p>
        </>
      )}
    </div>
  );
}
