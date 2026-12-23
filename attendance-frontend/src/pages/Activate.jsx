import { useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/client";
import AppShell from "../components/AppShell";
import { Card, Eyebrow, Field, Message, PrimaryButton, TextInput } from "../components/ui";

export default function Activate() {
  const [identifier, setIdentifier] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setMessage(null);

    if (password !== confirmPassword) {
      setMessage({ type: "error", text: "Passwords do not match." });
      return;
    }

    setLoading(true);
    try {
      const { data } = await api.post("/auth/activate/", { identifier, email, password });
      setMessage({ type: "success", text: data.detail });
      setIdentifier("");
      setEmail("");
      setPassword("");
      setConfirmPassword("");
    } catch (err) {
      const detail = err.response?.data?.detail;
      setMessage({
        type: "error",
        text: Array.isArray(detail) ? detail.join(" ") : detail || "Activation failed.",
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell>
      <Eyebrow live>COS Department Portal</Eyebrow>
      <h1 className="mb-3 font-display text-[34px] font-bold leading-tight tracking-[-0.5px]">
        Activate access to mark <span className="text-forest-600 dark:text-green-400">your presence.</span>
      </h1>
      <p className="mb-8 text-[15px] leading-6 text-ink/65 dark:text-cream/65">
        Use the matric number or staff ID already loaded by your department.
      </p>

      <Card>
        <form onSubmit={handleSubmit} className="space-y-4">
          {message && <Message type={message.type}>{message.text}</Message>}
          <Field label="Matric Number or Staff ID">
            <TextInput value={identifier} onChange={(e) => setIdentifier(e.target.value)} placeholder="2021/100001" required />
          </Field>
          <Field label="University Email">
            <TextInput type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@unn.edu.ng" />
          </Field>
          <Field label="Create Password">
            <TextInput type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </Field>
          <Field label="Confirm Password">
            <TextInput type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} required />
          </Field>
          <PrimaryButton disabled={loading}>{loading ? "Activating..." : "Activate Account"}</PrimaryButton>
        </form>
        <div className="mt-4 text-center text-sm text-ink/60 dark:text-cream/60">
          Already activated?{" "}
          <Link to="/login" className="font-semibold text-forest-600 dark:text-green-400">
            Log in
          </Link>
        </div>
      </Card>
    </AppShell>
  );
}
