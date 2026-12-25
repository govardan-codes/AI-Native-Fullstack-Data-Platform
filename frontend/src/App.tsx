import { FormEvent, useState } from "react";
type Item = { id: number; prompt: string; answer: string; status: string };

export default function App() {
  const [token, setToken] = useState("");
  const [role, setRole] = useState("");
  const [items, setItems] = useState<Item[]>([]);
  const [msg, setMsg] = useState("");

  async function api(path: string, method = "GET", body?: object, t = token) {
    const res = await fetch("/api" + path, {
      method, body: body && JSON.stringify(body),
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${t}` },
    });
    if (!res.ok) { const text = await res.text(); setMsg(text); throw new Error(text); }
    setMsg("");
    return path === "/export" ? res.text() : res.json();
  }
  const load = async (t = token) => setItems(await api("/items", "GET", undefined, t));
  const values = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    return Object.fromEntries(new FormData(e.currentTarget));
  };
  async function signIn(e: FormEvent<HTMLFormElement>) {
    const register = (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "register";
    const data = values(e);
    if (register) await api("/register", "POST", data);
    const r = await api("/login", "POST", data);
    setToken(r.token); setRole(r.role); await load(r.token);
  }
  async function add(e: FormEvent<HTMLFormElement>) {
    const form = e.currentTarget;
    await api("/items", "POST", values(e));
    form.reset(); await load();
  }
  async function review(id: number, status: string) {
    await api(`/items/${id}`, "PATCH", { status }); await load();
  }
  async function download() {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([await api("/export")]));
    a.download = "approved.csv"; a.click();
  }

  return (
    <main style={{ maxWidth: 640, margin: "40px auto", fontFamily: "system-ui", padding: 16 }}>
      <h1>Expert data review</h1>
      <p role="alert">{msg}</p>
      {!token ? (
        <form onSubmit={signIn}>
          <input name="email" type="email" placeholder="Email" required />
          <input name="password" type="password" placeholder="Password" minLength={8} required />
          <button value="login">Sign in</button> <button value="register">Create account</button>
        </form>
      ) : (
        <>
          <form onSubmit={add}>
            <input name="prompt" placeholder="Prompt" required />
            <input name="answer" placeholder="Answer" required />
            <button>Add entry</button>
          </form>
          {role === "reviewer" && <button onClick={download}>Export approved CSV</button>}
          {items.map(i => (
            <article key={i.id}>
              <h3>{i.prompt}</h3><p>{i.answer} ({i.status})</p>
              {role === "reviewer" && <>
                <button onClick={() => review(i.id, "approved")}>Approve</button>
                <button onClick={() => review(i.id, "rejected")}>Reject</button>
              </>}
            </article>
          ))}
        </>
      )}
    </main>
  );
}
