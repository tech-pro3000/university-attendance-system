import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import { Card, Eyebrow, Field, Message, PrimaryButton, TextInput } from "../components/ui";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const profile = await login(username, password);
      navigate(profile.role === "lecturer" ? "/lecturer" : "/student");
    } catch (err) {
      setError("Incorrect username or password.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell>
      <Eyebrow live>Attendance Portal</Eyebrow>
      <h1 className="mb-3 font-display text-[34px] font-bold leading-tight tracking-[-0.5px]">
        Sign in to mark <span className="text-forest-600 dark:text-green-400">your presence.</span>
      </h1>
      <p className="mb-8 text-[15px] leading-6 text-ink/65 dark:text-cream/65">
        Students sign in each class with the posted QR code. Lecturers manage live sessions and rosters.
      </p>

      <Card>
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && <Message type="error">{error}</Message>}
          <Field label="Matric Number or Username">
            <TextInput value={username} onChange={(e) => setUsername(e.target.value)} placeholder="2021/100001" required />
          </Field>
          <Field label="Password">
            <TextInput type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </Field>
          <PrimaryButton disabled={loading}>{loading ? "Signing in..." : "Sign in"}</PrimaryButton>
        </form>
        <div className="mt-4 text-center text-sm text-ink/60 dark:text-cream/60">
          First time here?{" "}
          <Link to="/activate" className="font-semibold text-forest-600 dark:text-green-400">
            Activate your account
          </Link>
        </div>
      </Card>
    </AppShell>
  );
}
