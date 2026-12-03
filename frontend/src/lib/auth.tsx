"use client";

// Ticket 07: who is signed in. The session is an httpOnly cookie the page cannot read, so the
// state comes from `/api/auth/me`. Any 401 from the backend (expired session, signed out in
// another tab) switches the app back to the sign-in screen.

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, ApiError, SIGNED_OUT_EVENT } from "./api";

type Status = "loading" | "signed-out" | "signed-in" | "unreachable";

type Ctx = {
  status: Status;
  email: string;
  /** The backend could not be reached while checking the session. */
  error: string;
  signIn: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, inviteCode: string) => Promise<void>;
  signOut: () => Promise<void>;
  retry: () => void;
};

const AuthContext = createContext<Ctx | null>(null);

type Me = { email: string };

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<Status>("loading");
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let live = true;
    api<Me>("/api/auth/me")
      .then((me) => {
        if (!live) return;
        setEmail(me.email);
        setStatus("signed-in");
      })
      .catch((e) => {
        if (!live) return;
        if (e instanceof ApiError && e.code === "not_signed_in") {
          setStatus("signed-out");
        } else {
          setError(e instanceof Error ? e.message : String(e));
          setStatus("unreachable");
        }
      });
    return () => {
      live = false;
    };
  }, [attempt]);

  useEffect(() => {
    const onSignedOut = () => setStatus("signed-out");
    window.addEventListener(SIGNED_OUT_EVENT, onSignedOut);
    return () => window.removeEventListener(SIGNED_OUT_EVENT, onSignedOut);
  }, []);

  const signedIn = useCallback((me: Me) => {
    setEmail(me.email);
    setError("");
    setStatus("signed-in");
  }, []);

  const signIn = useCallback(
    async (mail: string, password: string) => {
      signedIn(
        await api<Me>("/api/auth/sign-in", {
          method: "POST",
          body: JSON.stringify({ email: mail, password }),
        }),
      );
    },
    [signedIn],
  );

  const register = useCallback(
    async (mail: string, password: string, inviteCode: string) => {
      signedIn(
        await api<Me>("/api/auth/register", {
          method: "POST",
          body: JSON.stringify({ email: mail, password, invite_code: inviteCode }),
        }),
      );
    },
    [signedIn],
  );

  const signOut = useCallback(async () => {
    await api("/api/auth/sign-out", { method: "POST" });
    setEmail("");
    setStatus("signed-out");
  }, []);

  const retry = useCallback(() => {
    setStatus("loading");
    setAttempt((n) => n + 1);
  }, []);

  return (
    <AuthContext.Provider value={{ status, email, error, signIn, register, signOut, retry }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): Ctx {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
