import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { auth, getAccessToken, getLastActivity, getRefreshToken, markSessionActivity } from "./api";

const INACTIVITY_LIMIT_MS = 60 * 60 * 1000;
const ACTIVITY_EVENTS = ["mousemove", "mousedown", "keydown", "scroll", "touchstart", "pointerdown"];

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // Distinguishes "we haven't checked yet" from "checked, and there's no
  // user" — without this, a logged-in user briefly flashes the login page
  // on every page refresh while the /auth/me call is in flight.
  const [loading, setLoading] = useState(true);
  const lastRecordedActivity = useRef(0);

  const logout = useCallback(async () => {
    await auth.logout();
    setUser(null);
  }, []);

  useEffect(() => {
    // Either token being present is enough to attempt /auth/me: if the
    // access token has already expired by the time the page loads (it's
    // only good for 15 minutes), the request() helper in api.js
    // transparently refreshes it using the refresh token and retries —
    // no special handling needed here.
    if (!getAccessToken() && !getRefreshToken()) {
      setLoading(false);
      return;
    }
    if (Date.now() - getLastActivity() >= INACTIVITY_LIMIT_MS) {
      auth.logout().finally(() => {
        setUser(null);
        setLoading(false);
      });
      return;
    }
    auth
      .me()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!user) return undefined;

    const recordActivity = () => {
      const now = Date.now();
      // Throttle localStorage writes while still persisting recent activity
      // often enough for other tabs to observe it.
      if (now - lastRecordedActivity.current >= 1000) {
        lastRecordedActivity.current = now;
        markSessionActivity();
      }
    };
    const checkInactivity = () => {
      if (Date.now() - getLastActivity() >= INACTIVITY_LIMIT_MS) logout();
    };
    const interval = window.setInterval(checkInactivity, 1000);
    ACTIVITY_EVENTS.forEach((event) => window.addEventListener(event, recordActivity, { passive: true }));

    return () => {
      window.clearInterval(interval);
      ACTIVITY_EVENTS.forEach((event) => window.removeEventListener(event, recordActivity));
    };
  }, [user, logout]);

  const login = async (email, password) => {
    await auth.login(email, password);
    markSessionActivity();
    const me = await auth.me();
    setUser(me);
    return me;
  };

  const register = async (email, password) => {
    await auth.register(email, password);
    return login(email, password);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside an AuthProvider");
  return ctx;
}
