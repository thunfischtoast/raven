const OLLAMA_URL = process.env.OLLAMA_HOST || "http://localhost:11434";
const MODEL = process.env.RAVEN_E2E_MODEL || "qwen2:0.5b";

export async function ensureModelPulled(): Promise<void> {
    const tagsRes = await fetch(`${OLLAMA_URL}/api/tags`);
    if (!tagsRes.ok) throw new Error(`ollama /api/tags failed: ${tagsRes.status}`);
    const tags = await tagsRes.json();
    const present = (tags.models || []).some((m: { name: string }) =>
        m.name.startsWith(MODEL)
    );
    if (present) return;

    const pullRes = await fetch(`${OLLAMA_URL}/api/pull`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: MODEL, stream: false }),
    });
    if (!pullRes.ok) {
        throw new Error(`ollama pull ${MODEL} failed: ${pullRes.status}`);
    }
}
