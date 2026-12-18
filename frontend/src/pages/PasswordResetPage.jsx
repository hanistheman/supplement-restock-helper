import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { auth } from "../api";
import PasswordInput from "../components/PasswordInput";

export default function PasswordResetPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [token, setToken] = useState(searchParams.get("token") || "");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const passwordsMismatch = confirmPassword.length > 0 && password !== confirmPassword;

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    if (password !== confirmPassword) {
      setError("Passwords don't match.");
      return;
    }
    setSubmitting(true);
    try {
      await auth.resetPassword(token, password);
      navigate("/login", { replace: true, state: { message: "Password reset. You can now log in with your new password." } });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-sm mx-auto px-6 pt-20">
      <p className="font-mono text-xs tracking-widest uppercase text-accent mb-1.5">Account recovery</p>
      <h1 className="font-display text-2xl font-semibold mb-6 mt-0">Choose a new password</h1>
      <form onSubmit={handleSubmit} className="flex flex-col gap-3.5">
        <label className="flex flex-col gap-1.5 text-[13px] font-semibold text-ink-soft">
          Reset token
          <input required autoFocus={!token} value={token} onChange={(event) => setToken(event.target.value)} className="font-body text-sm font-normal text-ink border border-line rounded-lg px-2.5 py-2 bg-paper focus:outline-none focus:border-accent" />
        </label>
        <label className="flex flex-col gap-1.5 text-[13px] font-semibold text-ink-soft">
          New password
          <PasswordInput required minLength={8} value={password} onChange={(event) => setPassword(event.target.value)} className="font-body text-sm font-normal text-ink border border-line rounded-lg px-2.5 py-2 bg-paper focus:outline-none focus:border-accent" />
          <span className="text-xs font-normal text-ink-soft">At least 8 characters.</span>
        </label>
        <label className="flex flex-col gap-1.5 text-[13px] font-semibold text-ink-soft">
          Confirm new password
          <PasswordInput required minLength={8} value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} className={`font-body text-sm font-normal text-ink border rounded-lg px-2.5 py-2 bg-paper focus:outline-none ${passwordsMismatch ? "border-critical focus:border-critical" : "border-line focus:border-accent"}`} aria-invalid={passwordsMismatch} />
          {passwordsMismatch && <span className="text-xs font-normal text-critical">Passwords don't match.</span>}
        </label>
        {error && <p className="text-critical text-[13px] m-0">{error}</p>}
        <button type="submit" disabled={submitting || passwordsMismatch} className="bg-accent text-white font-semibold text-sm rounded-lg px-4.5 py-2.5 hover:shadow-lg hover:shadow-accent/25 active:translate-y-px transition disabled:opacity-60 mt-1">
          {submitting ? "Updating password…" : "Update password"}
        </button>
      </form>
      <p className="text-sm text-ink-soft mt-5"><Link to="/login" className="text-accent font-semibold hover:underline">Back to log in</Link></p>
    </div>
  );
}
